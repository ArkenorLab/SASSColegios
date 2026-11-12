"""Servicio de padres/acudientes: CRUD, vinculación con estudiantes, cuentas."""

from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import generate_activation_token, hash_password
from app.db.models import Guardian, Student, StudentGuardian, User
from app.schemas.guardians import (
    GuardianCreate,
    GuardianSearchParams,
    GuardianUpdate,
    StudentGuardianLink,
)


class GuardianService:
    """Lógica de negocio de padres/acudientes."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(self, data: GuardianCreate, institution_id: int) -> Guardian:
        """Crea un nuevo padre/acudiente."""
        guardian = Guardian(
            institution_id=institution_id,
            **data.model_dump(),
        )
        self._db.add(guardian)
        await self._db.commit()
        await self._db.refresh(guardian)
        return guardian

    async def get_by_id(self, guardian_id: int, institution_id: int) -> Guardian | None:
        """Obtiene un padre/acudiente por ID."""
        result = await self._db.execute(
            select(Guardian).where(
                Guardian.id == guardian_id,
                Guardian.institution_id == institution_id,
                Guardian.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        institution_id: int,
        params: GuardianSearchParams,
    ) -> tuple[list[Guardian], int]:
        """Lista padres/acudientes con paginación y búsqueda."""
        query = select(Guardian).where(
            Guardian.institution_id == institution_id,
            Guardian.deleted_at.is_(None),
        )

        if params.q:
            search = f"%{params.q}%"
            query = query.where(
                or_(
                    Guardian.first_name.ilike(search),
                    Guardian.last_name.ilike(search),
                    Guardian.document_number.ilike(search),
                    Guardian.email.ilike(search),
                )
            )

        count_query = select(Guardian).where(
            Guardian.institution_id == institution_id,
            Guardian.deleted_at.is_(None),
        )
        if params.q:
            search = f"%{params.q}%"
            count_query = count_query.where(
                or_(
                    Guardian.first_name.ilike(search),
                    Guardian.last_name.ilike(search),
                    Guardian.document_number.ilike(search),
                    Guardian.email.ilike(search),
                )
            )

        total_result = await self._db.execute(count_query)
        total = len(total_result.scalars().all())

        offset = (params.page - 1) * params.page_size
        query = query.offset(offset).limit(params.page_size)

        result = await self._db.execute(query)
        items = result.scalars().all()

        return items, total

    async def update(
        self,
        guardian_id: int,
        institution_id: int,
        data: GuardianUpdate,
    ) -> Guardian | None:
        """Actualiza un padre/acudiente existente."""
        guardian = await self.get_by_id(guardian_id, institution_id)
        if guardian is None:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(guardian, field, value)

        await self._db.commit()
        await self._db.refresh(guardian)
        return guardian

    async def soft_delete(self, guardian_id: int, institution_id: int) -> bool:
        """Marca un padre/acudiente como eliminado (soft delete)."""
        guardian = await self.get_by_id(guardian_id, institution_id)
        if guardian is None:
            return False

        guardian.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        return True

    # ── Vinculación estudiante ↔ tutor ──
    async def link_student(
        self,
        student_id: int,
        guardian_id: int,
        link: StudentGuardianLink,
        institution_id: int,
    ) -> StudentGuardian:
        """Vincula un estudiante con un tutor (relación student_guardians)."""
        # Verificar que ambos pertenecen a la institución
        student_result = await self._db.execute(
            select(Student).where(
                Student.id == student_id,
                Student.institution_id == institution_id,
                Student.deleted_at.is_(None),
            )
        )
        student = student_result.scalar_one_or_none()
        if student is None:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Estudiante no encontrado",
            )

        guardian_result = await self._db.execute(
            select(Guardian).where(
                Guardian.id == guardian_id,
                Guardian.institution_id == institution_id,
                Guardian.deleted_at.is_(None),
            )
        )
        guardian = guardian_result.scalar_one_or_none()
        if guardian is None:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tutor no encontrado",
            )

        existing = await self._db.execute(
            select(StudentGuardian).where(
                StudentGuardian.student_id == student_id,
                StudentGuardian.guardian_id == guardian_id,
            )
        )
        if existing.scalar_one_or_none() is not None:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La relación ya existe",
            )

        student_guardian = StudentGuardian(
            student_id=student_id,
            guardian_id=guardian_id,
            relationship_type=link.relationship_type,
            is_primary_contact=link.is_primary_contact,
            financial_responsible=link.financial_responsible,
        )
        self._db.add(student_guardian)
        await self._db.commit()
        await self._db.refresh(student_guardian)
        return student_guardian

    async def get_students_for_guardian(
        self,
        guardian_id: int,
        institution_id: int,
    ) -> list[Student]:
        """Obtiene los estudiantes vinculados a un tutor."""
        result = await self._db.execute(
            select(Student)
            .join(StudentGuardian, StudentGuardian.student_id == Student.id)
            .where(
                StudentGuardian.guardian_id == guardian_id,
                Student.institution_id == institution_id,
                Student.deleted_at.is_(None),
            )
        )
        return result.scalars().all()

    async def get_guardians_for_student(
        self,
        student_id: int,
        institution_id: int,
    ) -> list[Guardian]:
        """Obtiene los tutores vinculados a un estudiante."""
        result = await self._db.execute(
            select(Guardian)
            .join(StudentGuardian, StudentGuardian.guardian_id == Guardian.id)
            .where(
                StudentGuardian.student_id == student_id,
                Guardian.institution_id == institution_id,
                Guardian.deleted_at.is_(None),
            )
        )
        return result.scalars().all()

    # ── Crear cuenta de usuario para un tutor ──
    async def create_user_account(
        self,
        guardian_id: int,
        institution_id: int,
        email: str,
        password: str,
        role_id: int,
    ) -> User:
        """Crea una cuenta de usuario para un tutor (enlace de activación pendiente)."""
        guardian = await self.get_by_id(guardian_id, institution_id)
        if guardian is None:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tutor no encontrado",
            )

        if guardian.user_id is not None:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El tutor ya tiene una cuenta de usuario",
            )

        # Verificar email único
        existing = await self._db.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none() is not None:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El email ya está registrado",
            )

        user = User(
            institution_id=institution_id,
            role_id=role_id,
            email=email,
            password_hash=hash_password(password),
            first_name=guardian.first_name,
            last_name=guardian.last_name,
            phone=guardian.phone,
            is_active=True,
            must_change_password=True,
            activated_at=None,
        )
        self._db.add(user)
        await self._db.commit()
        await self._db.refresh(user)

        # Vincular usuario al tutor
        guardian.user_id = user.id
        await self._db.commit()

        # Generar token de activación y almacenarlo en Redis
        from app.services.session import SessionService
        from redis.asyncio import Redis
        from app.core.config import get_settings

        settings = get_settings()
        redis = Redis.from_url(settings.redis_url)
        try:
            token = generate_activation_token()
            await SessionService(redis).store_activation(token, user.id)
        finally:
            await redis.aclose()

        return user