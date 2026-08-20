from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import (
    AcademicPeriod,
    Course,
    Enrollment,
    Score,
    Student,
    Subject,
    TeacherAssignment,
    User,
)


async def create_subject(db: AsyncSession, *, institution_id: int, name: str) -> Subject:
    subject = Subject(institution_id=institution_id, name=name)
    db.add(subject)
    await db.flush()
    return subject


async def get_subject_by_name(db: AsyncSession, institution_id: int, name: str) -> Subject | None:
    stmt = select(Subject).where(Subject.institution_id == institution_id, Subject.name == name)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_subject_by_id(
    db: AsyncSession, institution_id: int, subject_id: int
) -> Subject | None:
    stmt = select(Subject).where(Subject.id == subject_id, Subject.institution_id == institution_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_subjects(db: AsyncSession, institution_id: int) -> list[Subject]:
    stmt = select(Subject).where(Subject.institution_id == institution_id).order_by(Subject.name)
    return list((await db.execute(stmt)).scalars().all())


async def get_course_in_institution(
    db: AsyncSession, institution_id: int, course_id: int
) -> Course | None:
    """Un `Course` no tiene `institution_id` propio (ver modelo) — se

    resuelve vía `Grade`, mismo patrón que el resto del esquema académico.
    """
    stmt = (
        select(Course)
        .join(Course.grade)
        .where(Course.id == course_id, Course.grade.has(institution_id=institution_id))
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def create_teacher_assignment(
    db: AsyncSession, *, course_id: int, subject_id: int, teacher_user_id: int
) -> TeacherAssignment:
    assignment = TeacherAssignment(
        course_id=course_id, subject_id=subject_id, teacher_user_id=teacher_user_id
    )
    db.add(assignment)
    await db.flush()
    return assignment


async def get_teacher_assignment(
    db: AsyncSession, *, course_id: int, subject_id: int, teacher_user_id: int
) -> TeacherAssignment | None:
    # `subject` precargado: `TeacherAssignmentPublic.from_model` (API) lee
    # `obj.subject.name`, y este repo se usa para recargar la asignación
    # recién creada/reasignada antes de responder — sin esto, `MissingGreenlet`.
    stmt = (
        select(TeacherAssignment)
        .options(selectinload(TeacherAssignment.subject))
        .where(
            TeacherAssignment.course_id == course_id,
            TeacherAssignment.subject_id == subject_id,
            TeacherAssignment.teacher_user_id == teacher_user_id,
        )
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def list_assignments_for_teacher(
    db: AsyncSession, teacher_user_id: int
) -> list[TeacherAssignment]:
    stmt = (
        select(TeacherAssignment)
        .options(selectinload(TeacherAssignment.subject))
        .where(TeacherAssignment.teacher_user_id == teacher_user_id)
    )
    return list((await db.execute(stmt)).scalars().all())


async def list_assignments_for_institution(
    db: AsyncSession, institution_id: int, *, course_id: int | None = None
) -> list[tuple[TeacherAssignment, str]]:
    """Vista administrativa (pantalla `/admin/materias`) — `TeacherAssignment`

    no tiene `institution_id` propio (se deriva vía `subject_id`, ver el
    modelo), así que se filtra con un `JOIN` a `Subject`, igual que
    `get_course_in_institution` lo hace vía `Grade`. El email del profesor
    se resuelve con un `JOIN` a `User` en la misma consulta (mismo patrón
    que `AuditLog` con el email del actor, Fase 19) — nunca se agregó una
    relación ORM `TeacherAssignment.teacher` porque ningún otro modelo del
    proyecto declara una relación directa a `User`.
    """
    stmt = (
        select(TeacherAssignment, User.email)
        .join(Subject, Subject.id == TeacherAssignment.subject_id)
        .join(User, User.id == TeacherAssignment.teacher_user_id)
        .options(selectinload(TeacherAssignment.subject))
        .where(Subject.institution_id == institution_id)
    )
    if course_id is not None:
        stmt = stmt.where(TeacherAssignment.course_id == course_id)
    stmt = stmt.order_by(TeacherAssignment.id)
    rows = (await db.execute(stmt)).all()
    return [(assignment, email) for assignment, email in rows]


async def get_enrollment_for_period(
    db: AsyncSession, *, student_id: int, academic_period_id: int
) -> Enrollment | None:
    """Resuelve la matrícula (y por lo tanto el curso) del estudiante para

    el año académico al que pertenece este periodo — un estudiante tiene
    como máximo una matrícula por año (`UniqueConstraint` en `Enrollment`).
    """
    period = await db.get(AcademicPeriod, academic_period_id)
    if period is None:
        return None
    stmt = select(Enrollment).where(
        Enrollment.student_id == student_id,
        Enrollment.academic_year_id == period.academic_year_id,
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def upsert_score(
    db: AsyncSession,
    *,
    student_id: int,
    course_id: int,
    subject_id: int,
    academic_period_id: int,
    value: Decimal,
    comments: str | None,
    graded_by_user_id: int,
) -> Score:
    stmt = select(Score).where(
        Score.student_id == student_id,
        Score.subject_id == subject_id,
        Score.academic_period_id == academic_period_id,
    )
    score = (await db.execute(stmt)).scalar_one_or_none()
    if score is None:
        score = Score(
            student_id=student_id,
            course_id=course_id,
            subject_id=subject_id,
            academic_period_id=academic_period_id,
            value=value,
            comments=comments,
            graded_by_user_id=graded_by_user_id,
        )
        db.add(score)
    else:
        score.value = value
        score.comments = comments
        score.graded_by_user_id = graded_by_user_id
    await db.flush()
    return score


async def list_roster_with_scores(
    db: AsyncSession, *, course_id: int, subject_id: int, academic_period_id: int
) -> list[tuple[Student, Score | None]]:
    """El libro de calificaciones de un profesor: cada estudiante

    matriculado (no retirado) en el curso, con su nota de esta
    materia+periodo si ya la tiene.
    """
    stmt = (
        select(Student)
        .join(Enrollment, Enrollment.student_id == Student.id)
        .where(Enrollment.course_id == course_id, Enrollment.deleted_at.is_(None))
        .order_by(Student.first_name, Student.last_name)
    )
    students = list((await db.execute(stmt)).scalars().all())

    scores_stmt = select(Score).where(
        Score.course_id == course_id,
        Score.subject_id == subject_id,
        Score.academic_period_id == academic_period_id,
    )
    scores_by_student = {s.student_id: s for s in (await db.execute(scores_stmt)).scalars().all()}
    return [(student, scores_by_student.get(student.id)) for student in students]


async def list_scores_for_student(db: AsyncSession, student_id: int) -> list[Score]:
    stmt = (
        select(Score)
        .options(selectinload(Score.subject))
        .where(Score.student_id == student_id)
        .order_by(Score.academic_period_id)
    )
    return list((await db.execute(stmt)).scalars().all())
