"""Seed data for development (fictitious data only — never real children's data).

Usage:
    cd backend
    python -m scripts.seed
"""

import asyncio
from datetime import datetime, timezone

from passlib.context import CryptContext

from app.db.models import (
    AcademicPeriod,
    AcademicYear,
    Base,
    Course,
    Grade,
    Institution,
    Permission,
    ReportGrade,
    Role,
    RolePermission,
    Student,
    User,
)
from app.core.security import hash_password
from app.db.session import AsyncSessionLocal, engine

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

INSTITUTION_NAME = "Happy Face"
INSTITUTION_SLUG = "happyface"


async def seed() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        # ── Institution ──
        institution = Institution(
            name=INSTITUTION_NAME,
            slug=INSTITUTION_SLUG,
            type="school",
            is_private=True,
            config='{"currency": "COP", "timezone": "America/Bogota"}',
        )
        session.add(institution)
        await session.flush()

        # ── Roles ──
        role_director = Role(name="director", description="Dirección administrativa completa")
        role_parent = Role(name="parent", description="Padre / acudiente — acceso solo a sus hijos")
        role_teacher = Role(name="teacher", description="Docente (preparado para fase futura)")
        role_student = Role(name="student", description="Estudiante (preparado para fase futura)")
        session.add_all([role_director, role_parent, role_teacher, role_student])
        await session.flush()

        # ── Permissions ──
        perms = [
            ("students:read", "Ver estudiantes"),
            ("students:write", "Crear/editar estudiantes"),
            ("guardians:read", "Ver padres/acudientes"),
            ("guardians:write", "Crear/editar padres/acudientes"),
            ("enrollments:read", "Ver matrículas"),
            ("enrollments:write", "Crear/editar matrículas"),
            ("payments:read", "Ver pagos"),
            ("payments:write", "Registrar pagos"),
            ("reports:read", "Ver boletines"),
            ("reports:write", "Subir boletines"),
            ("courses:read", "Ver cursos/grados"),
            ("courses:write", "Crear/editar cursos/grados"),
            ("users:read", "Ver usuarios"),
            ("users:write", "Crear/editar usuarios"),
            ("audit:read", "Ver auditoría"),
            ("settings:read", "Ver configuración"),
            ("settings:write", "Editar configuración"),
        ]
        permission_objs = [Permission(name=p[0], description=p[1]) for p in perms]
        session.add_all(permission_objs)
        await session.flush()

        # Director gets all permissions
        for perm in permission_objs:
            session.add(RolePermission(role_id=role_director.id, permission_id=perm.id))

        # ── Directora por defecto ──
        directora_user = User(
            institution_id=institution.id,
            role_id=role_director.id,
            email="directora@jardinhappyface.com",
            password_hash=hash_password("Director2024!"),
            first_name="María",
            last_name="Directora",
            phone="3000000000",
            is_active=True,
            must_change_password=False,
            activated_at=datetime.now(timezone.utc),
        )
        session.add(directora_user)
        await session.flush()

        # ── Academic year ──
        ay = AcademicYear(
            institution_id=institution.id,
            name="2027",
            is_active=True,
        )
        session.add(ay)
        await session.flush()

        # ── Periods ──
        for i, name in enumerate(["Periodo 1", "Periodo 2", "Periodo 3", "Periodo 4"], start=1):
            session.add(
                AcademicPeriod(
                    institution_id=institution.id,
                    academic_year_id=ay.id,
                    name=name,
                    order=i,
                    is_active=(i == 1),
                )
            )

        # ── Grades ──
        grades_data = [
            ("Párvulo", 1), ("Pre-Jardín", 2), ("Jardín", 3), ("Transición", 4),
            ("Primero", 5), ("Segundo", 6), ("Tercero", 7), ("Cuarto", 8),
            ("Quinto", 9), ("Sexto", 10), ("Séptimo", 11), ("Octavo", 12),
            ("Noveno", 13), ("Décimo", 14), ("Undécimo", 15),
        ]
        grade_objs = []
        for name, order in grades_data:
            g = Grade(institution_id=institution.id, name=name, order=order, is_active=True)
            session.add(g)
            grade_objs.append(g)
        await session.flush()

        # ── Courses for 2027 ──
        for g in grade_objs[:4]:  # Preescolar: párvulo a transición
            for letter in ["A", "B"]:
                session.add(
                    Course(
                        institution_id=institution.id,
                        grade_id=g.id,
                        academic_year_id=ay.id,
                        name=f"{g.name} {letter}",
                        capacity=25,
                        is_active=True,
                    )
                )

        await session.commit()
        print("Seed data created successfully.")


if __name__ == "__main__":
    asyncio.run(seed())