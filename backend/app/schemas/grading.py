from decimal import Decimal

from pydantic import BaseModel, Field

from app.db.models import Score, Student, Subject, TeacherAssignment


class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class SubjectPublic(BaseModel):
    id: int
    name: str
    active: bool

    @classmethod
    def from_model(cls, obj: Subject) -> "SubjectPublic":
        return cls(id=obj.id, name=obj.name, active=obj.active)


class TeacherAssignmentCreate(BaseModel):
    course_id: int
    subject_id: int
    teacher_user_id: int


class TeacherAssignmentPublic(BaseModel):
    id: int
    course_id: int
    subject_id: int
    subject_name: str
    teacher_user_id: int
    teacher_email: str

    @classmethod
    def from_model(cls, obj: TeacherAssignment, *, teacher_email: str) -> "TeacherAssignmentPublic":
        return cls(
            id=obj.id,
            course_id=obj.course_id,
            subject_id=obj.subject_id,
            subject_name=obj.subject.name,
            teacher_user_id=obj.teacher_user_id,
            teacher_email=teacher_email,
        )


class ScoreCreate(BaseModel):
    student_id: int
    subject_id: int
    academic_period_id: int
    # 0-100, amplio a propósito: la escala real (1-5, 0-10, 0-100) es
    # política de cada institución, no algo que el sistema deba asumir.
    value: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    comments: str | None = None


class ScorePublic(BaseModel):
    id: int
    student_id: int
    course_id: int
    subject_id: int
    academic_period_id: int
    value: Decimal
    comments: str | None

    @classmethod
    def from_model(cls, obj: Score) -> "ScorePublic":
        return cls(
            id=obj.id,
            student_id=obj.student_id,
            course_id=obj.course_id,
            subject_id=obj.subject_id,
            academic_period_id=obj.academic_period_id,
            value=obj.value,
            comments=obj.comments,
        )


class SubjectScorePublic(BaseModel):
    """Nota de un estudiante, con el nombre de la materia ya resuelto —

    para la vista de boletín estructurado (portal Acudiente, ficha del
    estudiante en /admin).
    """

    subject_id: int
    subject_name: str
    academic_period_id: int
    value: Decimal
    comments: str | None

    @classmethod
    def from_model(cls, obj: Score) -> "SubjectScorePublic":
        return cls(
            subject_id=obj.subject_id,
            subject_name=obj.subject.name,
            academic_period_id=obj.academic_period_id,
            value=obj.value,
            comments=obj.comments,
        )


class RosterEntryPublic(BaseModel):
    student_id: int
    first_name: str
    last_name: str
    score: ScorePublic | None

    @classmethod
    def from_model(cls, student: Student, score: Score | None) -> "RosterEntryPublic":
        return cls(
            student_id=student.id,
            first_name=student.first_name,
            last_name=student.last_name,
            score=ScorePublic.from_model(score) if score is not None else None,
        )
