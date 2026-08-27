"""Seed de un roster ficticio de 20 estudiantes para demo/QA.

Nunca usar con datos reales de niños (ver SECURITY.md — sección "Datos de
desarrollo"). Idempotente: busca por llave natural (doc_number, email,
nombre de curso/materia/periodo de cobro) antes de insertar, igual que
`scripts/seed.py` — se puede correr varias veces sin duplicar filas.

Requiere que `scripts/seed.py` ya se haya corrido antes (institución
"happy-face", año académico 2026, roles por institución, conceptos de pago
"Matrícula"/"Mensualidad"). No toca ni reasigna nada de esa base — a
propósito nunca modifica a Juan Pérez/docente@happyface.internal/Jardín A,
porque esos son fixtures que usan los specs de Playwright ya committeados
(`grading-flow.spec.ts`, `docente-messaging-flow.spec.ts`,
`portal-guardian-flow.spec.ts`).

Cubre los 4 cursos de guardería (Párvulo/Pre-Jardín/Jardín/Transición, uno
por grado), cada uno con su profesor, y los 20 estudiantes nuevos
distribuidos con distintos estados reales de matrícula (activo,
matriculado reciente, pendiente de aprobación, pre-matrícula en espera de
cupo, retirado, cancelado) y su cartera asociada (matrícula + mensualidades
en distintos estados: pagada, vencida, parcial, pendiente, anulada).

Uso:
    DATABASE_URL=... python -m scripts.seed_roster
"""

import asyncio
import unicodedata
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.db.enums import (
    EnrollmentStatus,
    GuardianRelationshipType,
    PaymentConceptType,
    PaymentStatus,
    StudentStatus,
    TuitionChargeStatus,
    UserStatus,
)
from app.db.models import (
    AcademicYear,
    Course,
    Enrollment,
    Grade,
    Guardian,
    Institution,
    Payment,
    PaymentConcept,
    Student,
    StudentGuardian,
    Subject,
    TeacherAssignment,
    TuitionCharge,
    User,
)
from app.db.session import AsyncSessionLocal
from app.domain.billing import compute_status
from app.repositories import roles as roles_repo

# Misma política de mora que MORA_POLICY en scripts/seed.py (Setting
# "mora_policy") — hardcodeada acá en vez de leída de `Setting` porque este
# script solo necesita el número para decidir qué estado de cartera es
# coherente con cada fecha de vencimiento, no para aplicar ninguna regla.
GRACE_DAYS = 10

MATRICULA_AMOUNT = Decimal("450000.00")
MENSUALIDAD_AMOUNT = Decimal("380000.00")
DEMO_PASSWORD = "CambiarAhora123!"

_ACCENTS = str.maketrans("áéíóúÁÉÍÓÚñÑ", "aeiouAEIOUnN")


def _email(first_name: str, last_name: str) -> str:
    slug = f"{first_name} {last_name}".translate(_ACCENTS)
    slug = unicodedata.normalize("NFKD", slug).encode("ascii", "ignore").decode()
    return slug.lower().replace(" ", ".") + "@happyface.internal"


@dataclass
class StudentSeed:
    first_name: str
    last_name: str
    sex: str
    birth_date: date
    doc_suffix: int
    course_name: str
    guardian_first: str
    guardian_last: str
    guardian_relationship: GuardianRelationshipType
    guardian_doc_suffix: int
    group: str


# Edades estándar de guardería colombiana por grado, referidas a la fecha
# real de ejecución del script (no a un "hoy" fijo): Párvulo 2 años,
# Pre-Jardín 3, Jardín 4, Transición 5. Los `birth_date` de abajo caen entre
# enero y julio del año correspondiente para que la edad calculada
# (`app.domain.students.calculate_age`) sea exacta sin importar el día
# exacto de agosto en que se corra esto (evita el borde "cumple años hoy
# mismo").
#
# Grupos (estado real de matrícula + cartera):
#   ACTIVO_PAGADA/VENCIDA/PARCIAL/PENDIENTE — matriculados y asistiendo,
#     variando el estado de la mensualidad de agosto para mostrar los 4
#     estados reales de cartera a la vez.
#   MATRICULADO — matrícula recién pagada, aún no se le generó mensualidad.
#   PENDIENTE — matrícula en revisión de documentos, cargo de matrícula sin
#     pagar todavía (vence a fin de mes, no es mora, solo no ha llegado la
#     fecha).
#   PRE_MATRICULA — en lista de espera de cupo, sin ningún cargo generado.
#   RETIRADO — asistió una parte del año y se retiró a mitad de año.
#   CANCELADO — la matrícula se canceló antes de completarse, cargo
#     anulado, nunca pagó nada.
STUDENTS: list[StudentSeed] = [
    StudentSeed(
        "Mateo",
        "Rodríguez",
        "M",
        date(2024, 3, 10),
        1,
        "Párvulo A",
        "Diana",
        "Rodríguez",
        GuardianRelationshipType.MADRE,
        1,
        "ACTIVO_PAGADA",
    ),
    StudentSeed(
        "Isabella",
        "Torres",
        "F",
        date(2024, 5, 22),
        2,
        "Párvulo A",
        "Andrés",
        "Torres",
        GuardianRelationshipType.PADRE,
        2,
        "PENDIENTE",
    ),
    StudentSeed(
        "Samuel",
        "Vargas",
        "M",
        date(2024, 2, 14),
        3,
        "Párvulo A",
        "Patricia",
        "Vargas",
        GuardianRelationshipType.MADRE,
        3,
        "ACTIVO_PAGADA",
    ),
    StudentSeed(
        "Valentina",
        "Ríos",
        "F",
        date(2024, 6, 30),
        4,
        "Párvulo A",
        "Jorge",
        "Ríos",
        GuardianRelationshipType.PADRE,
        4,
        "MATRICULADO",
    ),
    StudentSeed(
        "Emiliano",
        "Castañeda",
        "M",
        date(2024, 1, 5),
        5,
        "Párvulo A",
        "Claudia",
        "Castañeda",
        GuardianRelationshipType.MADRE,
        5,
        "PRE_MATRICULA",
    ),
    StudentSeed(
        "Sofía",
        "Ortiz",
        "F",
        date(2023, 4, 18),
        6,
        "Pre-Jardín A",
        "Ricardo",
        "Ortiz",
        GuardianRelationshipType.PADRE,
        6,
        "ACTIVO_PAGADA",
    ),
    StudentSeed(
        "Santiago",
        "Molina",
        "M",
        date(2023, 7, 2),
        7,
        "Pre-Jardín A",
        "Marcela",
        "Molina",
        GuardianRelationshipType.MADRE,
        7,
        "PENDIENTE",
    ),
    StudentSeed(
        "Camila",
        "Salazar",
        "F",
        date(2023, 3, 25),
        8,
        "Pre-Jardín A",
        "Hernán",
        "Salazar",
        GuardianRelationshipType.PADRE,
        8,
        "ACTIVO_PAGADA",
    ),
    StudentSeed(
        "Nicolás",
        "Herrera",
        "M",
        date(2023, 5, 9),
        9,
        "Pre-Jardín A",
        "Liliana",
        "Herrera",
        GuardianRelationshipType.MADRE,
        9,
        "ACTIVO_VENCIDA",
    ),
    StudentSeed(
        "Mariana",
        "Cordero",
        "F",
        date(2023, 1, 30),
        10,
        "Pre-Jardín A",
        "Fabián",
        "Cordero",
        GuardianRelationshipType.PADRE,
        10,
        "MATRICULADO",
    ),
    StudentSeed(
        "Gabriel",
        "Cárdenas",
        "M",
        date(2022, 6, 11),
        11,
        "Jardín A",
        "Sandra",
        "Cárdenas",
        GuardianRelationshipType.MADRE,
        11,
        "ACTIVO_VENCIDA",
    ),
    StudentSeed(
        "Luciana",
        "Peña",
        "F",
        date(2022, 2, 27),
        12,
        "Jardín A",
        "Camilo",
        "Peña",
        GuardianRelationshipType.PADRE,
        12,
        "MATRICULADO",
    ),
    StudentSeed(
        "Sebastián",
        "Guerrero",
        "M",
        date(2022, 4, 14),
        13,
        "Jardín A",
        "Natalia",
        "Guerrero",
        GuardianRelationshipType.MADRE,
        13,
        "ACTIVO_PARCIAL",
    ),
    StudentSeed(
        "Antonella",
        "Reyes",
        "F",
        date(2022, 7, 19),
        14,
        "Jardín A",
        "Iván",
        "Reyes",
        GuardianRelationshipType.PADRE,
        14,
        "ACTIVO_PARCIAL",
    ),
    StudentSeed(
        "David",
        "Navarro",
        "M",
        date(2022, 3, 8),
        15,
        "Jardín A",
        "Paola",
        "Navarro",
        GuardianRelationshipType.MADRE,
        15,
        "RETIRADO",
    ),
    StudentSeed(
        "Valeria",
        "Mendoza",
        "F",
        date(2021, 5, 16),
        16,
        "Transición A",
        "Óscar",
        "Mendoza",
        GuardianRelationshipType.PADRE,
        16,
        "ACTIVO_PENDIENTE",
    ),
    StudentSeed(
        "Joaquín",
        "Aguirre",
        "M",
        date(2021, 6, 23),
        17,
        "Transición A",
        "Verónica",
        "Aguirre",
        GuardianRelationshipType.MADRE,
        17,
        "PENDIENTE",
    ),
    StudentSeed(
        "Emma",
        "Restrepo",
        "F",
        date(2021, 1, 12),
        18,
        "Transición A",
        "Felipe",
        "Restrepo",
        GuardianRelationshipType.PADRE,
        18,
        "ACTIVO_PENDIENTE",
    ),
    StudentSeed(
        "Tomás",
        "Bautista",
        "M",
        date(2021, 4, 5),
        19,
        "Transición A",
        "Carolina",
        "Bautista",
        GuardianRelationshipType.MADRE,
        19,
        "MATRICULADO",
    ),
    StudentSeed(
        "Manuela",
        "Cifuentes",
        "F",
        date(2021, 7, 27),
        20,
        "Transición A",
        "Julián",
        "Cifuentes",
        GuardianRelationshipType.PADRE,
        20,
        "CANCELADO",
    ),
]

GRADES = [("Párvulo", 1), ("Pre-Jardín", 2), ("Jardín", 3), ("Transición", 4)]
COURSES = {
    "Párvulo": ("Párvulo A", "Laura", "Gómez"),
    "Pre-Jardín": ("Pre-Jardín A", "Andrea", "Ramírez"),
    "Jardín": ("Jardín A", None, None),  # reusa docente@happyface.internal (Fase 18)
    "Transición": ("Transición A", "Diana", "Castro"),
}


async def _get_or_create_grade(
    session: AsyncSession, institution_id: int, name: str, order: int
) -> Grade:
    grade = (
        await session.execute(
            select(Grade).where(Grade.institution_id == institution_id, Grade.name == name)
        )
    ).scalar_one_or_none()
    if grade is None:
        grade = Grade(institution_id=institution_id, name=name, order=order)
        session.add(grade)
        await session.flush()
    return grade


async def _get_or_create_course(
    session: AsyncSession, grade_id: int, academic_year_id: int, name: str, capacity: int
) -> Course:
    course = (
        await session.execute(
            select(Course).where(
                Course.grade_id == grade_id,
                Course.academic_year_id == academic_year_id,
                Course.name == name,
            )
        )
    ).scalar_one_or_none()
    if course is None:
        course = Course(
            grade_id=grade_id, academic_year_id=academic_year_id, name=name, capacity=capacity
        )
        session.add(course)
        await session.flush()
    return course


async def _get_or_create_user(
    session: AsyncSession, *, institution_id: int, email: str, role_id: int
) -> User:
    user = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        user = User(
            institution_id=institution_id,
            email=email,
            password_hash=hash_password(DEMO_PASSWORD),
            role_id=role_id,
            status=UserStatus.ACTIVO,
            must_change_password=False,
        )
        session.add(user)
        await session.flush()
    return user


async def _charge_with_payment(
    session: AsyncSession,
    *,
    student: Student,
    enrollment: Enrollment,
    concept_id: int,
    period_label: str,
    amount: Decimal,
    generated_at: date,
    due_date: date,
    paid_amount: Decimal | None,
    paid_at: date | None,
    registered_by_user_id: int,
    receipt_seq: list[int],
    force_status: TuitionChargeStatus | None = None,
) -> TuitionCharge:
    charge = (
        await session.execute(
            select(TuitionCharge).where(
                TuitionCharge.student_id == student.id,
                TuitionCharge.period_label == period_label,
            )
        )
    ).scalar_one_or_none()
    if charge is not None:
        return charge

    status = force_status or compute_status(
        balance=amount - (paid_amount or Decimal("0")),
        paid=paid_amount or Decimal("0"),
        due_date=due_date,
        grace_days=GRACE_DAYS,
        today=date.today(),
        current_status=TuitionChargeStatus.PENDIENTE,
    )
    charge = TuitionCharge(
        student_id=student.id,
        enrollment_id=enrollment.id,
        concept_id=concept_id,
        period_label=period_label,
        amount=amount,
        generated_at=generated_at,
        due_date=due_date,
        status=status,
    )
    session.add(charge)
    await session.flush()

    if paid_amount is not None and paid_at is not None:
        receipt_seq[0] += 1
        session.add(
            Payment(
                charge_id=charge.id,
                amount=paid_amount,
                method="TRANSFERENCIA",
                paid_at=datetime.combine(paid_at, datetime.min.time(), tzinfo=UTC),
                registered_by_user_id=registered_by_user_id,
                receipt_number=f"REC-2026-{2000 + receipt_seq[0]}",
                status=PaymentStatus.ACTIVO,
            )
        )
    return charge


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        institution = (
            await session.execute(select(Institution).where(Institution.slug == "happy-face"))
        ).scalar_one_or_none()
        if institution is None:
            raise RuntimeError(
                "No existe la institución 'happy-face' — corré antes `python -m scripts.seed`."
            )

        academic_year = (
            await session.execute(select(AcademicYear).where(AcademicYear.year == 2026))
        ).scalar_one_or_none()
        if academic_year is None:
            raise RuntimeError(
                "No existe el año académico 2026 — corré antes `python -m scripts.seed`."
            )

        director_role = await roles_repo.get_by_name(session, "DIRECTOR", institution.id)
        docente_role = await roles_repo.get_by_name(session, "DOCENTE", institution.id)
        padre_role = await roles_repo.get_by_name(session, "PADRE", institution.id)
        estudiante_role = await roles_repo.get_by_name(session, "ESTUDIANTE", institution.id)
        assert director_role and docente_role and padre_role and estudiante_role

        director_user = (
            await session.execute(select(User).where(User.email == "director@happyface.internal"))
        ).scalar_one()

        docente_fixture_user = (
            await session.execute(select(User).where(User.email == "docente@happyface.internal"))
        ).scalar_one()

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
            await session.flush()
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

        # Materia genérica de guardería, distinta de "Matemáticas" (que
        # queda reservada al fixture de Jardín A que usan los E2E) — cubre
        # los 3 cursos/profesores nuevos.
        subject = (
            await session.execute(select(Subject).where(Subject.name == "Desarrollo Integral"))
        ).scalar_one_or_none()
        if subject is None:
            subject = Subject(institution_id=institution.id, name="Desarrollo Integral")
            session.add(subject)
            await session.flush()

        # Grados + cursos + profesor por curso.
        courses_by_name: dict[str, Course] = {}
        for grade_name, grade_order in GRADES:
            grade = await _get_or_create_grade(session, institution.id, grade_name, grade_order)
            course_name, teacher_first, teacher_last = COURSES[grade_name]
            course = await _get_or_create_course(
                session, grade.id, academic_year.id, course_name, capacity=15
            )
            courses_by_name[course_name] = course

            if teacher_first is None:
                teacher_user = docente_fixture_user
            else:
                assert teacher_last is not None
                teacher_email = _email(teacher_first, teacher_last)
                teacher_user = await _get_or_create_user(
                    session,
                    institution_id=institution.id,
                    email=teacher_email,
                    role_id=docente_role.id,
                )

            existing_assignment = (
                await session.execute(
                    select(TeacherAssignment).where(
                        TeacherAssignment.course_id == course.id,
                        TeacherAssignment.subject_id == subject.id,
                        TeacherAssignment.teacher_user_id == teacher_user.id,
                    )
                )
            ).scalar_one_or_none()
            if existing_assignment is None and teacher_first is not None:
                session.add(
                    TeacherAssignment(
                        course_id=course.id,
                        subject_id=subject.id,
                        teacher_user_id=teacher_user.id,
                    )
                )
                await session.flush()

        receipt_seq = [0]
        created_students = 0
        created_guardians = 0
        created_users = 0

        for row in STUDENTS:
            course = courses_by_name[row.course_name]

            guardian = (
                await session.execute(
                    select(Guardian).where(
                        Guardian.institution_id == institution.id,
                        Guardian.doc_type == "CC",
                        Guardian.doc_number == f"20002{row.guardian_doc_suffix:05d}",
                    )
                )
            ).scalar_one_or_none()
            if guardian is None:
                guardian_email = _email(row.guardian_first, row.guardian_last)
                guardian_user = await _get_or_create_user(
                    session,
                    institution_id=institution.id,
                    email=guardian_email,
                    role_id=padre_role.id,
                )
                created_users += 1
                guardian = Guardian(
                    institution_id=institution.id,
                    user_id=guardian_user.id,
                    first_name=row.guardian_first,
                    last_name=row.guardian_last,
                    doc_type="CC",
                    doc_number=f"20002{row.guardian_doc_suffix:05d}",
                    phone="+57 300 0000000",
                    email=guardian_email,
                )
                session.add(guardian)
                await session.flush()
                created_guardians += 1

            student = (
                await session.execute(
                    select(Student).where(
                        Student.institution_id == institution.id,
                        Student.doc_type == "RC",
                        Student.doc_number == f"20001{row.doc_suffix:05d}",
                    )
                )
            ).scalar_one_or_none()
            if student is None:
                student_status = {
                    "ACTIVO_PAGADA": StudentStatus.ACTIVO,
                    "ACTIVO_VENCIDA": StudentStatus.ACTIVO,
                    "ACTIVO_PARCIAL": StudentStatus.ACTIVO,
                    "ACTIVO_PENDIENTE": StudentStatus.ACTIVO,
                    "MATRICULADO": StudentStatus.MATRICULADO,
                    "PENDIENTE": StudentStatus.PREINSCRITO,
                    "PRE_MATRICULA": StudentStatus.PREINSCRITO,
                    "RETIRADO": StudentStatus.RETIRADO,
                    "CANCELADO": StudentStatus.PREINSCRITO,
                }[row.group]

                student_email = _email(row.first_name, row.last_name)
                student_user = await _get_or_create_user(
                    session,
                    institution_id=institution.id,
                    email=student_email,
                    role_id=estudiante_role.id,
                )
                created_users += 1

                student = Student(
                    institution_id=institution.id,
                    user_id=student_user.id,
                    email=student_email,
                    first_name=row.first_name,
                    last_name=row.last_name,
                    doc_type="RC",
                    doc_number=f"20001{row.doc_suffix:05d}",
                    birth_date=row.birth_date,
                    sex=row.sex,
                    status=student_status,
                )
                session.add(student)
                await session.flush()
                created_students += 1

                session.add(
                    StudentGuardian(
                        student_id=student.id,
                        guardian_id=guardian.id,
                        relationship_type=row.guardian_relationship,
                        is_primary_contact=True,
                        financial_responsible=True,
                    )
                )
                await session.flush()

            enrollment = (
                await session.execute(
                    select(Enrollment).where(
                        Enrollment.student_id == student.id,
                        Enrollment.academic_year_id == academic_year.id,
                    )
                )
            ).scalar_one_or_none()
            if enrollment is not None:
                continue  # ya sembrado en una corrida anterior, no reprocesar cargos.

            enrollment_status = {
                "ACTIVO_PAGADA": EnrollmentStatus.MATRICULADO,
                "ACTIVO_VENCIDA": EnrollmentStatus.MATRICULADO,
                "ACTIVO_PARCIAL": EnrollmentStatus.MATRICULADO,
                "ACTIVO_PENDIENTE": EnrollmentStatus.MATRICULADO,
                "MATRICULADO": EnrollmentStatus.MATRICULADO,
                "PENDIENTE": EnrollmentStatus.PENDIENTE,
                "PRE_MATRICULA": EnrollmentStatus.PRE_MATRICULA,
                "RETIRADO": EnrollmentStatus.RETIRADO,
                "CANCELADO": EnrollmentStatus.CANCELADO,
            }[row.group]

            enrolled_at = None
            withdrawn_at = None
            withdrawal_reason = None
            if row.group.startswith("ACTIVO") or row.group == "RETIRADO":
                enrolled_at = datetime(2026, 1, 20, tzinfo=UTC)
            elif row.group == "MATRICULADO":
                enrolled_at = datetime(2026, 8, 1, tzinfo=UTC)
            if row.group == "RETIRADO":
                withdrawn_at = datetime(2026, 4, 15, tzinfo=UTC)
                withdrawal_reason = "Traslado de ciudad por motivos laborales de la familia."

            enrollment = Enrollment(
                student_id=student.id,
                academic_year_id=academic_year.id,
                course_id=course.id,
                enrolled_by_guardian_id=guardian.id,
                status=enrollment_status,
                enrolled_at=enrolled_at,
                withdrawn_at=withdrawn_at,
                withdrawal_reason=withdrawal_reason,
            )
            session.add(enrollment)
            await session.flush()

            if row.group == "PRE_MATRICULA":
                continue  # en lista de espera de cupo, sin ningún cargo todavía.

            if row.group == "CANCELADO":
                await _charge_with_payment(
                    session,
                    student=student,
                    enrollment=enrollment,
                    concept_id=matricula_concept.id,
                    period_label="Matrícula 2026",
                    amount=MATRICULA_AMOUNT,
                    generated_at=date(2026, 8, 1),
                    due_date=date(2026, 8, 30),
                    paid_amount=None,
                    paid_at=None,
                    registered_by_user_id=director_user.id,
                    receipt_seq=receipt_seq,
                    force_status=TuitionChargeStatus.ANULADA,
                )
                continue

            if row.group == "PENDIENTE":
                await _charge_with_payment(
                    session,
                    student=student,
                    enrollment=enrollment,
                    concept_id=matricula_concept.id,
                    period_label="Matrícula 2026",
                    amount=MATRICULA_AMOUNT,
                    generated_at=date(2026, 8, 1),
                    due_date=date(2026, 8, 30),
                    paid_amount=None,
                    paid_at=None,
                    registered_by_user_id=director_user.id,
                    receipt_seq=receipt_seq,
                )
                continue

            if row.group == "MATRICULADO":
                await _charge_with_payment(
                    session,
                    student=student,
                    enrollment=enrollment,
                    concept_id=matricula_concept.id,
                    period_label="Matrícula 2026",
                    amount=MATRICULA_AMOUNT,
                    generated_at=date(2026, 8, 1),
                    due_date=date(2026, 8, 15),
                    paid_amount=MATRICULA_AMOUNT,
                    paid_at=date(2026, 8, 5),
                    registered_by_user_id=director_user.id,
                    receipt_seq=receipt_seq,
                )
                continue

            if row.group == "RETIRADO":
                await _charge_with_payment(
                    session,
                    student=student,
                    enrollment=enrollment,
                    concept_id=matricula_concept.id,
                    period_label="Matrícula 2026",
                    amount=MATRICULA_AMOUNT,
                    generated_at=date(2026, 1, 15),
                    due_date=date(2026, 1, 31),
                    paid_amount=MATRICULA_AMOUNT,
                    paid_at=date(2026, 1, 16),
                    registered_by_user_id=director_user.id,
                    receipt_seq=receipt_seq,
                )
                await _charge_with_payment(
                    session,
                    student=student,
                    enrollment=enrollment,
                    concept_id=mensualidad_concept.id,
                    period_label="Mensualidad Marzo 2026",
                    amount=MENSUALIDAD_AMOUNT,
                    generated_at=date(2026, 3, 1),
                    due_date=date(2026, 3, 10),
                    paid_amount=MENSUALIDAD_AMOUNT,
                    paid_at=date(2026, 3, 9),
                    registered_by_user_id=director_user.id,
                    receipt_seq=receipt_seq,
                )
                continue

            # Los 4 sabores de "ACTIVO_*": matrícula + mensualidad de julio
            # siempre pagadas (llegaron al día hasta el mes pasado), la
            # mensualidad de agosto es la que varía para mostrar los 4
            # estados reales de cartera a la vez.
            await _charge_with_payment(
                session,
                student=student,
                enrollment=enrollment,
                concept_id=matricula_concept.id,
                period_label="Matrícula 2026",
                amount=MATRICULA_AMOUNT,
                generated_at=date(2026, 1, 15),
                due_date=date(2026, 1, 31),
                paid_amount=MATRICULA_AMOUNT,
                paid_at=date(2026, 1, 16),
                registered_by_user_id=director_user.id,
                receipt_seq=receipt_seq,
            )
            await _charge_with_payment(
                session,
                student=student,
                enrollment=enrollment,
                concept_id=mensualidad_concept.id,
                period_label="Mensualidad Julio 2026",
                amount=MENSUALIDAD_AMOUNT,
                generated_at=date(2026, 7, 1),
                due_date=date(2026, 7, 10),
                paid_amount=MENSUALIDAD_AMOUNT,
                paid_at=date(2026, 7, 8),
                registered_by_user_id=director_user.id,
                receipt_seq=receipt_seq,
            )

            if row.group == "ACTIVO_PAGADA":
                await _charge_with_payment(
                    session,
                    student=student,
                    enrollment=enrollment,
                    concept_id=mensualidad_concept.id,
                    period_label="Mensualidad Agosto 2026",
                    amount=MENSUALIDAD_AMOUNT,
                    generated_at=date(2026, 8, 1),
                    due_date=date(2026, 8, 10),
                    paid_amount=MENSUALIDAD_AMOUNT,
                    paid_at=date(2026, 8, 9),
                    registered_by_user_id=director_user.id,
                    receipt_seq=receipt_seq,
                )
            elif row.group == "ACTIVO_VENCIDA":
                await _charge_with_payment(
                    session,
                    student=student,
                    enrollment=enrollment,
                    concept_id=mensualidad_concept.id,
                    period_label="Mensualidad Agosto 2026",
                    amount=MENSUALIDAD_AMOUNT,
                    generated_at=date(2026, 8, 1),
                    due_date=date(2026, 8, 10),
                    paid_amount=None,
                    paid_at=None,
                    registered_by_user_id=director_user.id,
                    receipt_seq=receipt_seq,
                )
            elif row.group == "ACTIVO_PARCIAL":
                await _charge_with_payment(
                    session,
                    student=student,
                    enrollment=enrollment,
                    concept_id=mensualidad_concept.id,
                    period_label="Mensualidad Agosto 2026",
                    amount=MENSUALIDAD_AMOUNT,
                    generated_at=date(2026, 8, 1),
                    due_date=date(2026, 8, 15),
                    paid_amount=Decimal("200000.00"),
                    paid_at=date(2026, 8, 16),
                    registered_by_user_id=director_user.id,
                    receipt_seq=receipt_seq,
                )
            elif row.group == "ACTIVO_PENDIENTE":
                await _charge_with_payment(
                    session,
                    student=student,
                    enrollment=enrollment,
                    concept_id=mensualidad_concept.id,
                    period_label="Mensualidad Agosto 2026",
                    amount=MENSUALIDAD_AMOUNT,
                    generated_at=date(2026, 8, 1),
                    due_date=date(2026, 8, 25),
                    paid_amount=None,
                    paid_at=None,
                    registered_by_user_id=director_user.id,
                    receipt_seq=receipt_seq,
                )

        await session.commit()
        print("Seed de roster completado.")
        print(f"  Estudiantes nuevos: {created_students}")
        print(f"  Acudientes nuevos: {created_guardians}")
        print(f"  Usuarios nuevos: {created_users}")
        print(f"  Pagos registrados: {receipt_seq[0]}")
        print(f"  Contraseña de todas las cuentas nuevas: {DEMO_PASSWORD}")
        print("  Emails: nombre.apellido@happyface.internal (ver STUDENTS en este script).")


if __name__ == "__main__":
    asyncio.run(seed())
