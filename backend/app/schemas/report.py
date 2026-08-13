from datetime import datetime

from pydantic import BaseModel

from app.db.models import Report


class ReportPublic(BaseModel):
    id: int
    student_id: int
    academic_year_id: int
    academic_period_id: int
    version: int
    uploaded_by_user_id: int
    uploaded_at: datetime

    @classmethod
    def from_model(cls, obj: Report) -> "ReportPublic":
        return cls(
            id=obj.id,
            student_id=obj.student_id,
            academic_year_id=obj.academic_year_id,
            academic_period_id=obj.academic_period_id,
            version=obj.version,
            uploaded_by_user_id=obj.uploaded_by_user_id,
            uploaded_at=obj.uploaded_at,
        )


class ReportDownloadResponse(BaseModel):
    url: str
    expires_in: int
