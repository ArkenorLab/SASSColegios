from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin


class Subject(Base, TimestampMixin):
    """Materia/asignatura (Fase 34) — catálogo institucional, independiente

    de "Curso": en este sistema un `Course` es un grupo/sección (ej.
    "Jardín A"), no una asignatura (ver ARCHITECTURE.md). Un profesor se
    asigna a la combinación curso+materia (ver `TeacherAssignment`), no
    solo al curso — mismo patrón que `Grade`: catálogo institucional,
    reusable año a año.
    """

    __tablename__ = "subjects"
    __table_args__ = (UniqueConstraint("institution_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    name: Mapped[str] = mapped_column(String(100))
    active: Mapped[bool] = mapped_column(default=True)


class TeacherAssignment(Base, TimestampMixin):
    """Asigna un DOCENTE a una materia dentro de un curso (Fase 34).

    Sin `institution_id` propio a propósito (igual que `Course`): se
    deriva vía `subject_id → Subject.institution_id`, para no denormalizar
    donde ya existe una cadena corta hasta la institución — mismo criterio
    que el resto del esquema académico.

    Es la primitiva anti-IDOR de las notas: un docente solo puede
    calificar dentro de sus propias asignaciones (ver
    `app.services.authorization.user_can_grade`) — un profesor puede
    tener uno o varios cursos, y una o varias materias por curso.
    """

    __tablename__ = "teacher_assignments"
    __table_args__ = (UniqueConstraint("course_id", "subject_id", "teacher_user_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    teacher_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    subject: Mapped[Subject] = relationship()


class Score(Base, TimestampMixin):
    """Calificación estructurada de un estudiante en una materia, para un

    periodo académico (Fase 34) — a diferencia de `Report` (boletín, un
    archivo PDF subido), esto es un valor numérico editable por
    estudiante+materia+periodo, con comentario opcional. `course_id` queda
    denormalizado desde la matrícula del estudiante a propósito: permite
    la consulta "notas de este curso+materia+periodo" (el libro de
    calificaciones del profesor) sin pasar por `Enrollment` en cada
    lectura.
    """

    __tablename__ = "scores"
    __table_args__ = (UniqueConstraint("student_id", "subject_id", "academic_period_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    academic_period_id: Mapped[int] = mapped_column(ForeignKey("academic_periods.id"))
    # Precisión 5,2 (hasta 100.00): la escala real (1-5, 0-10, 0-100) es
    # política de cada institución, no algo que este esquema deba asumir
    # — se valida en `app.schemas.grading.ScoreCreate` (0-100), amplio a
    # propósito para no reventar contra ninguna escala real usada hoy.
    value: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    comments: Mapped[str | None] = mapped_column(Text, default=None)
    graded_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    subject: Mapped[Subject] = relationship()
