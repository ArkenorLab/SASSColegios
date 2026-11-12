"""Servicio de matrículas y documentos de matrícula."""

from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    DocumentType,
    Enrollment,
    EnrollmentDocument,
)
from app.schemas.enrollments import (
    DocumentTypeCreate,
    DocumentTypeUpdate,
    EnrollmentCreate,
    EnrollmentDocumentCreate,
    EnrollmentUpdate,
)


class EnrollmentService:
    """Lógica de negocio de matrículas y documentos."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ── DocumentType ──
    async def create_document_type(
        self, data: DocumentTypeCreate, institution_id: int
    ) -> DocumentType:
        dt = DocumentType(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(dt)
        await self._db.commit()
        await self._db.refresh(dt)
        return dt

    async def list_document_types(self, institution_id: int) -> list[DocumentType]:
        result = await self._db.execute(
            select(DocumentType).where(
                DocumentType.institution_id == institution_id,
                DocumentType.deleted_at.is_(None),
            )
        )
        return result.scalars().all()

    # ── Enrollment ──
    async def create_enrollment(
        self, data: EnrollmentCreate, institution_id: int
    ) -> Enrollment:
        enrollment = Enrollment(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(enrollment)
        await self._db.commit()
        await self._db.refresh(enrollment)
        return enrollment

    async def get_enrollment(
        self, enrollment_id: int, institution_id: int
    ) -> Enrollment | None:
        result = await self._db.execute(
            select(Enrollment).where(
                Enrollment.id == enrollment_id,
                Enrollment.institution_id == institution_id,
                Enrollment.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def list_enrollments(
        self,
        institution_id: int,
        student_id: int | None = None,
        course_id: int | None = None,
        year_id: int | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Enrollment], int]:
        query = select(Enrollment).where(
            Enrollment.institution_id == institution_id,
            Enrollment.deleted_at.is_(None),
        )
        if student_id:
            query = query.where(Enrollment.student_id == student_id)
        if course_id:
            query = query.where(Enrollment.course_id == course_id)
        if year_id:
            query = query.where(Enrollment.academic_year_id == year_id)
        if status:
            query = query.where(Enrollment.status == status)

        count_query = select(Enrollment).where(
            Enrollment.institution_id == institution_id,
            Enrollment.deleted_at.is_(None),
        )
        if student_id:
            count_query = count_query.where(Enrollment.student_id == student_id)
        if course_id:
            count_query = count_query.where(Enrollment.course_id == course_id)
        if year_id:
            count_query = count_query.where(Enrollment.academic_year_id == year_id)
        if status:
            count_query = count_query.where(Enrollment.status == status)

        total_result = await self._db.execute(count_query)
        total = len(total_result.scalars().all())

        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)
        result = await self._db.execute(query)
        items = result.scalars().all()

        return items, total

    async def update_enrollment(
        self,
        enrollment_id: int,
        institution_id: int,
        data: EnrollmentUpdate,
    ) -> Enrollment | None:
        enrollment = await self.get_enrollment(enrollment_id, institution_id)
        if enrollment is None:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(enrollment, field, value)
        await self._db.commit()
        await self._db.refresh(enrollment)
        return enrollment

    async def delete_enrollment(
        self, enrollment_id: int, institution_id: int
    ) -> bool:
        enrollment = await self.get_enrollment(enrollment_id, institution_id)
        if enrollment is None:
            return False
        enrollment.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        return True

    # ── EnrollmentDocument ──
    async def upload_enrollment_document(
        self,
        enrollment_id: int,
        institution_id: int,
        data: EnrollmentDocumentCreate,
    ) -> EnrollmentDocument:
        # Verificar que la matrícula pertenece a la institución
        enrollment = await self.get_enrollment(enrollment_id, institution_id)
        if enrollment is None:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Matrícula no encontrada",
            )

        doc = EnrollmentDocument(
            enrollment_id=enrollment_id,
            **data.model_dump(),
        )
        self._db.add(doc)
        await self._db.commit()
        await self._db.refresh(doc)
        return doc

    async def list_enrollment_documents(
        self, enrollment_id: int, institution_id: int
    ) -> list[EnrollmentDocument]:
        # Verificar que la matrícula pertenece a la institución
        enrollment = await self.get_enrollment(enrollment_id, institution_id)
        if enrollment is None:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Matrícula no encontrada",
            )

        result = await self._db.execute(
            select(EnrollmentDocument).where(
                EnrollmentDocument.enrollment_id == enrollment_id,
            )
        )
        return result.scalars().all()