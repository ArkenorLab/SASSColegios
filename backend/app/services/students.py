"""Servicio de estudiantes: CRUD, soft delete, búsqueda con paginación."""

from datetime import UTC

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Student
from app.schemas.students import (
    StudentCreate,
    StudentSearchParams,
    StudentUpdate,
)


class StudentService:
    """Lógica de negocio de estudiantes."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(self, data: StudentCreate, institution_id: int) -> Student:
        """Crea un nuevo estudiante."""
        student = Student(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(student)
        await self._db.commit()
        await self._db.refresh(student)
        return student

    async def get_by_id(self, student_id: int, institution_id: int) -> Student | None:
        """Obtiene un estudiante por ID (perteneciente a la institución)."""
        result = await self._db.execute(
            select(Student).where(
                Student.id == student_id,
                Student.institution_id == institution_id,
                Student.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        institution_id: int,
        params: StudentSearchParams,
    ) -> tuple[list[Student], int]:
        """Lista estudiantes con paginación y filtros de búsqueda."""
        query = select(Student).where(
            Student.institution_id == institution_id,
            Student.deleted_at.is_(None),
        )

        # Búsqueda por nombre, apellido o documento
        if params.q:
            search = f"%{params.q}%"
            query = query.where(
                or_(
                    Student.first_name.ilike(search),
                    Student.last_name.ilike(search),
                    Student.document_number.ilike(search),
                )
            )

        if params.status:
            query = query.where(Student.status == params.status)

        # Contar total antes de paginar
        count_query = select(Student).where(
            Student.institution_id == institution_id,
            Student.deleted_at.is_(None),
        )
        if params.q:
            search = f"%{params.q}%"
            count_query = count_query.where(
                or_(
                    Student.first_name.ilike(search),
                    Student.last_name.ilike(search),
                    Student.document_number.ilike(search),
                )
            )
        if params.status:
            count_query = count_query.where(Student.status == params.status)

        total_result = await self._db.execute(count_query)
        total = len(total_result.scalars().all())

        # Paginación
        offset = (params.page - 1) * params.page_size
        query = query.offset(offset).limit(params.page_size)

        result = await self._db.execute(query)
        items = result.scalars().all()

        return items, total

    async def update(
        self,
        student_id: int,
        institution_id: int,
        data: StudentUpdate,
    ) -> Student | None:
        """Actualiza un estudiante existente."""
        student = await self.get_by_id(student_id, institution_id)
        if student is None:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(student, field, value)

        await self._db.commit()
        await self._db.refresh(student)
        return student

    async def soft_delete(self, student_id: int, institution_id: int) -> bool:
        """Marca un estudiante como eliminado (soft delete)."""
        student = await self.get_by_id(student_id, institution_id)
        if student is None:
            return False

        from datetime import datetime
        student.deleted_at = datetime.now(UTC)
        await self._db.commit()
        return True