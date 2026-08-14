from datetime import date

from pydantic import BaseModel


class CertificatePeriodPublic(BaseModel):
    academic_year_id: int
    year: int
    grade_name: str
    start_date: date
    end_date: date
    status: str


class CertificateDownloadResponse(BaseModel):
    url: str
    expires_in: int
