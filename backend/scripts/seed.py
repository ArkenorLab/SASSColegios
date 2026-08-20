"""Seed de datos ficticios para desarrollo.

Nunca usar con datos reales de niños (ver SECURITY.md — sección "Datos de
desarrollo"). Idempotente: se puede correr varias veces sin duplicar filas,
buscando por llaves naturales antes de insertar.

Uso:
    DATABASE_URL=... python -m scripts.seed
"""

import asyncio
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import select

from app.core.security import hash_password
from app.db.enums import (
    BillingMode,
    DocumentRequirement,
    EnrollmentStatus,
    GuardianRelationshipType,
    InstitutionType,
    PaymentConceptType,
    PaymentStatus,
    StudentStatus,
    TuitionChargeStatus,
    UserStatus,
)
from app.db.models import (
    AcademicPeriod,
    AcademicYear,
    Course,
    DocumentType,
    Enrollment,
    Grade,
    Guardian,
    Institution,
    Payment,
    PaymentConcept,
    Permission,
    Score,
    Setting,
    Student,
    StudentGuardian,
    Subject,
    TeacherAssignment,
    TuitionCharge,
    User,
)
from app.db.session import AsyncSessionLocal
from app.repositories import roles as roles_repo
from app.services import roles as roles_service

PERMISSIONS = [
    ("students:read", "Consultar estudiantes"),
    ("students:write", "Crear/editar estudiantes"),
    ("guardians:read", "Consultar todos los padres/acudientes de la institución"),
    ("guardians:write", "Crear/editar padres/acudientes, vincularlos a estudiantes"),
    ("guardians:read_self", "Consultar el propio perfil de acudiente"),
    ("guardians:write_self", "Editar el propio perfil de acudiente"),
    ("academic:read", "Consultar años académicos, periodos, grados y cursos"),
    ("academic:write", "Configurar años académicos, periodos, grados, cursos y tipos de documento"),
    ("enrollments:read", "Consultar matrículas"),
    ("enrollments:write", "Crear/editar matrículas"),
    ("payments:read", "Consultar pagos y cartera"),
    ("payments:write", "Registrar pagos"),
    ("payments:void", "Anular pagos"),
    ("reports:read", "Consultar boletines"),
    ("reports:write", "Subir boletines"),
    ("dashboard:read", "Consultar indicadores administrativos agregados de la institución"),
    ("events:read", "Consultar eventos"),
    ("events:write", "Crear/editar/cancelar eventos"),
    ("messaging:read", "Consultar conversaciones y mensajes propios"),
    ("messaging:write", "Iniciar conversaciones y enviar mensajes"),
    ("gallery:read", "Consultar álbumes y fotos según su visibilidad"),
    ("gallery:write", "Crear álbumes y subir fotos"),
    ("users:manage", "Gestionar usuarios, roles y permisos"),
    ("audit:read", "Consultar auditoría"),
    ("settings:manage", "Gestionar configuración institucional"),
    ("platform:manage", "Gestionar instituciones de la plataforma (Super Admin)"),
    ("scores:read", "Consultar calificaciones de estudiantes"),
    ("scores:write", "Registrar/editar calificaciones de estudiantes"),
]

# Roles/permisos por rol: ver app.services.roles.DEFAULT_ROLE_PERMISSIONS
# y seed_default_roles (Fase 25 — Role pasó a ser por institución, cada
# institución clona su propio catálogo; ese catálogo vive ahí para poder
# reusarlo también desde el alta de instituciones nuevas).

# Política de mora aprobada: solo aviso, sin bloqueo automático (ver
# ARCHITECTURE.md / decisiones pendientes resueltas).
MORA_POLICY = {"grace_days": 10, "auto_block": False, "blocked_actions": []}


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        institution = (
            await session.execute(select(Institution).where(Institution.slug == "happy-face"))
        ).scalar_one_or_none()
        if institution is None:
            institution = Institution(
                name="Happy Face",
                slug="happy-face",
                type=InstitutionType.GUARDERIA,
                billing_mode=BillingMode.PRIVADA,
            )
            session.add(institution)
            await session.flush()

        existing_setting = (
            await session.execute(select(Setting).where(Setting.key == "mora_policy"))
        ).scalar_one_or_none()
        if existing_setting is None:
            session.add(
                Setting(institution_id=institution.id, key="mora_policy", value=MORA_POLICY)
            )

        for code, description in PERMISSIONS:
            permission = (
                await session.execute(select(Permission).where(Permission.code == code))
            ).scalar_one_or_none()
            if permission is None:
                session.add(Permission(code=code, description=description))
        await session.flush()

        # Rol y usuario de plataforma (Fase 33) — sin institución, va antes
        # de `seed_default_roles` a propósito: ese exige que `platform:manage`
        # ya exista en el catálogo de `Permission` para poder excluirlo al
        # armar el conjunto "todos los permisos" de DIRECTOR.
        platform_role = await roles_service.seed_platform_role(session)
        superadmin_user = (
            await session.execute(select(User).where(User.email == "superadmin@happyface.internal"))
        ).scalar_one_or_none()
        if superadmin_user is None:
            superadmin_user = User(
                institution_id=None,
                email="superadmin@happyface.internal",
                password_hash=hash_password("CambiarAhora123!"),
                role_id=platform_role.id,
                status=UserStatus.ACTIVO,
                must_change_password=False,
            )
            session.add(superadmin_user)
            await session.flush()

        await roles_service.seed_default_roles(session, institution.id)
        director_role = await roles_repo.get_by_name(session, "DIRECTOR", institution.id)
        assert director_role is not None

        director_user = (
            await session.execute(select(User).where(User.email == "director@happyface.internal"))
        ).scalar_one_or_none()
        if director_user is None:
            director_user = User(
                institution_id=institution.id,
                email="director@happyface.internal",
                password_hash=hash_password("CambiarAhora123!"),
                role_id=director_role.id,
                status=UserStatus.ACTIVO,
                must_change_password=False,
            )
            session.add(director_user)
            await session.flush()

        docente_role = await roles_repo.get_by_name(session, "DOCENTE", institution.id)
        assert docente_role is not None

        docente_user = (
            await session.execute(select(User).where(User.email == "docente@happyface.internal"))
        ).scalar_one_or_none()
        if docente_user is None:
            docente_user = User(
                institution_id=institution.id,
                email="docente@happyface.internal",
                password_hash=hash_password("CambiarAhora123!"),
                role_id=docente_role.id,
                status=UserStatus.ACTIVO,
                must_change_password=False,
            )
            session.add(docente_user)
            await session.flush()

        academic_year = (
            await session.execute(select(AcademicYear).where(AcademicYear.year == 2026))
        ).scalar_one_or_none()
        if academic_year is None:
            academic_year = AcademicYear(
                institution_id=institution.id,
                year=2026,
                start_date=date(2026, 1, 20),
                end_date=date(2026, 11, 30),
                is_current=True,
            )
            session.add(academic_year)
            await session.flush()

            period_months = [
                (1, "Periodo 1", 1, 3),
                (2, "Periodo 2", 4, 6),
                (3, "Periodo 3", 7, 9),
                (4, "Periodo 4", 10, 11),
            ]
            for order, name, start_month, end_month in period_months:
                session.add(
                    AcademicPeriod(
                        academic_year_id=academic_year.id,
                        name=name,
                        order=order,
                        start_date=date(2026, start_month, 1),
                        end_date=date(2026, end_month, 28),
                    )
                )

        grade = (
            await session.execute(select(Grade).where(Grade.name == "Jardín"))
        ).scalar_one_or_none()
        if grade is None:
            for order, name in enumerate(
                ["Párvulo", "Pre-Jardín", "Jardín", "Transición"], start=1
            ):
                session.add(Grade(institution_id=institution.id, name=name, order=order))
            await session.flush()
            grade = (
                await session.execute(select(Grade).where(Grade.name == "Jardín"))
            ).scalar_one()

        course = (
            await session.execute(select(Course).where(Course.name == "Jardín A"))
        ).scalar_one_or_none()
        if course is None:
            course = Course(
                grade_id=grade.id, academic_year_id=academic_year.id, name="Jardín A", capacity=15
            )
            session.add(course)
            await session.flush()

        subject = (
            await session.execute(select(Subject).where(Subject.name == "Matemáticas"))
        ).scalar_one_or_none()
        if subject is None:
            subject = Subject(institution_id=institution.id, name="Matemáticas")
            session.add(subject)
            await session.flush()

        teacher_assignment = (
            await session.execute(
                select(TeacherAssignment).where(
                    TeacherAssignment.course_id == course.id,
                    TeacherAssignment.subject_id == subject.id,
                    TeacherAssignment.teacher_user_id == docente_user.id,
                )
            )
        ).scalar_one_or_none()
        if teacher_assignment is None:
            session.add(
                TeacherAssignment(
                    course_id=course.id,
                    subject_id=subject.id,
                    teacher_user_id=docente_user.id,
                )
            )
            await session.flush()

        if (await session.execute(select(DocumentType))).scalars().first() is None:
            session.add_all(
                [
                    DocumentType(institution_id=institution.id, name="Registro civil"),
                    DocumentType(institution_id=institution.id, name="Certificado de vacunas"),
                    DocumentType(
                        institution_id=institution.id,
                        name="Fotografías",
                        requirement=DocumentRequirement.OPCIONAL,
                    ),
                ]
            )

        matricula_concept = (
            await session.execute(select(PaymentConcept).where(PaymentConcept.name == "Matrícula"))
        ).scalar_one_or_none()
        if matricula_concept is None:
            matricula_concept = PaymentConcept(
                institution_id=institution.id,
                name="Matrícula",
                concept_type=PaymentConceptType.MATRICULA,
            )
            session.add(matricula_concept)
        mensualidad_concept = (
            await session.execute(
                select(PaymentConcept).where(PaymentConcept.name == "Mensualidad")
            )
        ).scalar_one_or_none()
        if mensualidad_concept is None:
            mensualidad_concept = PaymentConcept(
                institution_id=institution.id,
                name="Mensualidad",
                concept_type=PaymentConceptType.MENSUALIDAD,
            )
            session.add(mensualidad_concept)
        await session.flush()

        guardian = (
            await session.execute(select(Guardian).where(Guardian.doc_number == "1000111222"))
        ).scalar_one_or_none()
        if guardian is None:
            guardian = Guardian(
                institution_id=institution.id,
                first_name="Carlos",
                last_name="Pérez",
                doc_type="CC",
                doc_number="1000111222",
                phone="+57 300 1234567",
                email="carlos.perez@example.internal",
            )
            session.add(guardian)
            await session.flush()

        padre_role = await roles_repo.get_by_name(session, "PADRE", institution.id)
        assert padre_role is not None

        if guardian.user_id is None:
            padre_user = (
                await session.execute(select(User).where(User.email == "padre@happyface.internal"))
            ).scalar_one_or_none()
            if padre_user is None:
                padre_user = User(
                    institution_id=institution.id,
                    email="padre@happyface.internal",
                    password_hash=hash_password("CambiarAhora123!"),
                    role_id=padre_role.id,
                    status=UserStatus.ACTIVO,
                    must_change_password=False,
                )
                session.add(padre_user)
                await session.flush()
            guardian.user_id = padre_user.id

        student = (
            await session.execute(select(Student).where(Student.doc_number == "1000999888"))
        ).scalar_one_or_none()
        if student is None:
            student = Student(
                institution_id=institution.id,
                first_name="Juan",
                last_name="Pérez",
                doc_type="RC",
                doc_number="1000999888",
                birth_date=date(2021, 5, 10),
                sex="M",
                status=StudentStatus.ACTIVO,
            )
            session.add(student)
            await session.flush()

            session.add(
                StudentGuardian(
                    student_id=student.id,
                    guardian_id=guardian.id,
                    relationship_type=GuardianRelationshipType.PADRE,
                    is_primary_contact=True,
                    financial_responsible=True,
                )
            )

        estudiante_role = await roles_repo.get_by_name(session, "ESTUDIANTE", institution.id)
        assert estudiante_role is not None

        if student.user_id is None:
            estudiante_user = (
                await session.execute(
                    select(User).where(User.email == "estudiante@happyface.internal")
                )
            ).scalar_one_or_none()
            if estudiante_user is None:
                estudiante_user = User(
                    institution_id=institution.id,
                    email="estudiante@happyface.internal",
                    password_hash=hash_password("CambiarAhora123!"),
                    role_id=estudiante_role.id,
                    status=UserStatus.ACTIVO,
                    must_change_password=False,
                )
                session.add(estudiante_user)
                await session.flush()
            student.user_id = estudiante_user.id
            student.email = "estudiante@happyface.internal"

        enrollment = (
            await session.execute(select(Enrollment).where(Enrollment.student_id == student.id))
        ).scalar_one_or_none()
        if enrollment is None:
            enrollment = Enrollment(
                student_id=student.id,
                academic_year_id=academic_year.id,
                course_id=course.id,
                enrolled_by_guardian_id=guardian.id,
                status=EnrollmentStatus.MATRICULADO,
                enrolled_at=datetime(2026, 1, 15, tzinfo=UTC),
            )
            session.add(enrollment)
            await session.flush()

            paid_charge = TuitionCharge(
                student_id=student.id,
                enrollment_id=enrollment.id,
                concept_id=matricula_concept.id,
                period_label="Matrícula 2026",
                amount=Decimal("450000.00"),
                generated_at=date(2026, 1, 15),
                due_date=date(2026, 1, 31),
                status=TuitionChargeStatus.PAGADA,
            )
            session.add(paid_charge)
            await session.flush()
            session.add(
                Payment(
                    charge_id=paid_charge.id,
                    amount=Decimal("450000.00"),
                    method="TRANSFERENCIA",
                    paid_at=datetime(2026, 1, 16, tzinfo=UTC),
                    registered_by_user_id=director_user.id,
                    receipt_number="REC-2026-0001",
                    status=PaymentStatus.ACTIVO,
                )
            )

            session.add(
                TuitionCharge(
                    student_id=student.id,
                    enrollment_id=enrollment.id,
                    concept_id=mensualidad_concept.id,
                    period_label="Mensualidad Febrero 2026",
                    amount=Decimal("380000.00"),
                    generated_at=date(2026, 2, 1),
                    due_date=date(2026, 2, 10),
                    status=TuitionChargeStatus.PENDIENTE,
                )
            )

        first_period = (
            (
                await session.execute(
                    select(AcademicPeriod)
                    .where(AcademicPeriod.academic_year_id == academic_year.id)
                    .order_by(AcademicPeriod.order)
                )
            )
            .scalars()
            .first()
        )
        if first_period is not None:
            score = (
                await session.execute(
                    select(Score).where(
                        Score.student_id == student.id,
                        Score.subject_id == subject.id,
                        Score.academic_period_id == first_period.id,
                    )
                )
            ).scalar_one_or_none()
            if score is None:
                session.add(
                    Score(
                        student_id=student.id,
                        course_id=course.id,
                        subject_id=subject.id,
                        academic_period_id=first_period.id,
                        value=Decimal("90.00"),
                        comments="Buen desempeño en el primer periodo.",
                        graded_by_user_id=docente_user.id,
                    )
                )

        await session.commit()
        print("Seed completado.")
        print(f"  Institución: {institution.name}")
        print("  Super Admin: superadmin@happyface.internal / CambiarAhora123!")
        print("  Director: director@happyface.internal / CambiarAhora123!")
        print("  Docente: docente@happyface.internal / CambiarAhora123!")
        print("  Padre: padre@happyface.internal / CambiarAhora123!")
        print("  Estudiante: estudiante@happyface.internal / CambiarAhora123!")


if __name__ == "__main__":
    asyncio.run(seed())
