from datetime import datetime

from pydantic import BaseModel

from app.db.enums import EnrollmentDocumentStatus, EnrollmentStatus
from app.db.models import Enrollment, EnrollmentDocument
from app.schemas.academic import DocumentTypePublic


class EnrollmentCreate(BaseModel):
    student_id: int
    academic_year_id: int
    course_id: int
    enrolled_by_guardian_id: int | None = None


class EnrollmentStatusUpdate(BaseModel):
    status: EnrollmentStatus


class EnrollmentPublic(BaseModel):
    id: int
    student_id: int
    academic_year_id: int
    course_id: int
    status: EnrollmentStatus
    enrolled_at: datetime | None
    withdrawn_at: datetime | None
    withdrawal_reason: str | None

    @classmethod
    def from_model(cls, obj: Enrollment) -> "EnrollmentPublic":
        return cls(
            id=obj.id,
            student_id=obj.student_id,
            academic_year_id=obj.academic_year_id,
            course_id=obj.course_id,
            status=obj.status,
            enrolled_at=obj.enrolled_at,
            withdrawn_at=obj.withdrawn_at,
            withdrawal_reason=obj.withdrawal_reason,
        )


class EnrollmentPageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class EnrollmentPage(BaseModel):
    items: list[EnrollmentPublic]
    meta: EnrollmentPageMeta


class EnrollmentDocumentStatusUpdate(BaseModel):
    status: EnrollmentDocumentStatus


class EnrollmentDocumentPublic(BaseModel):
    document_type: DocumentTypePublic
    status: EnrollmentDocumentStatus
    uploaded_at: datetime | None

    @classmethod
    def from_model(cls, obj: EnrollmentDocument) -> "EnrollmentDocumentPublic":
        return cls(
            document_type=DocumentTypePublic.from_model(obj.document_type),
            status=obj.status,
            uploaded_at=obj.uploaded_at,
        )
