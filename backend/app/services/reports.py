"""Servicio de boletines (reports): subir, listar, reemplazar, descargar con URL firmada."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Report, Student
from app.infrastructure.storage import StorageService
from app.schemas.reports import ReportCreate, ReportUpdate


class ReportService:
    """Lógica de negocio de boletines."""

    def __init__(self, db: AsyncSession, storage: StorageService) -> None:
        self._db = db
        self._storage = storage

    async def upload(
        self,
        data: ReportCreate,
        institution_id: int,
        uploaded_by: int,
        file_data: bytes,
        content_type: str,
    ) -> Report:
        """Sube un boletín y guarda la referencia en la BD."""
        # Verificar que el estudiante pertenece a la institución
        result = await self._db.execute(
            select(Student).where(
                Student.id == data.student_id,
                Student.institution_id == institution_id,
                Student.deleted_at.is_(None),
            )
        )
        student = result.scalar_one_or_none()
        if student is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Estudiante no encontrado",
            )

        # Determinar el siguiente número de versión
        last_version_result = await self._db.execute(
            select(Report.version).where(
                Report.student_id == data.student_id,
                Report.academic_period_id == data.academic_period_id,
                Report.deleted_at.is_(None),
            ).order_by(Report.version.desc()).limit(1)
        )
        last_version = last_version_result.scalar_one_or_none()
        new_version = (last_version or 0) + 1

        # Subir a storage
        object_name = self._storage._object_name(
            f"reports/{institution_id}/{data.student_id}", data.file_name
        )
        file_url = await self._storage.upload(file_data, object_name, content_type)

        # Marcar versiones anteriores como reemplazadas
        await self._db.execute(
            select(Report).where(
                Report.student_id == data.student_id,
                Report.academic_period_id == data.academic_period_id,
                Report.deleted_at.is_(None),
            )
        )
        # Soft-delete versiones previas
        prev_result = await self._db.execute(
            select(Report).where(
                Report.student_id == data.student_id,
                Report.academic_period_id == data.academic_period_id,
                Report.deleted_at.is_(None),
            )
        )
        for prev in prev_result.scalars().all():
            prev.deleted_at = datetime.now(timezone.utc)
            prev.replaced_by = None  # se establecerá tras crear la nueva

        report = Report(
            institution_id=institution_id,
            student_id=data.student_id,
            academic_period_id=data.academic_period_id,
            file_url=file_url,
            file_name=data.file_name,
            version=new_version,
            uploaded_by=uploaded_by,
        )
        self._db.add(report)
        await self._db.commit()
        await self._db.refresh(report)

        # Actualizar replaced_by en versiones previas
        for prev in prev_result.scalars().all():
            prev.replaced_by = report.id
        await self._db.commit()

        return report

    async def get_by_id(
        self, report_id: int, institution_id: int
    ) -> Report | None:
        result = await self._db.execute(
            select(Report).where(
                Report.id == report_id,
                Report.institution_id == institution_id,
                Report.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def list_reports(
        self,
        institution_id: int,
        student_id: Optional[int] = None,
        period_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Report], int]:
        query = select(Report).where(
            Report.institution_id == institution_id,
            Report.deleted_at.is_(None),
        )
        if student_id:
            query = query.where(Report.student_id == student_id)
        if period_id:
            query = query.where(Report.academic_period_id == period_id)

        count_query = select(Report).where(
            Report.institution_id == institution_id,
            Report.deleted_at.is_(None),
        )
        if student_id:
            count_query = count_query.where(Report.student_id == student_id)
        if period_id:
            count_query = count_query.where(Report.academic_period_id == period_id)

        total_result = await self._db.execute(count_query)
        total = len(total_result.scalars().all())

        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)
        result = await self._db.execute(query)
        items = result.scalars().all()

        return items, total

    async def get_download_url(
        self, report_id: int, institution_id: int
    ) -> str:
        """Retorna una URL firmada temporal para descargar el boletín."""
        report = await self.get_by_id(report_id, institution_id)
        if report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Boletín no encontrado",
            )
        # Extraer el object_name de la URL de storage
        object_name = report.file_url.split("/")[-1]
        return await self._storage.generate_signed_url(object_name)

    async def soft_delete(
        self, report_id: int, institution_id: int
    ) -> bool:
        report = await self.get_by_id(report_id, institution_id)
        if report is None:
            return False
        report.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        return True