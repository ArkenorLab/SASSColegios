import io
from datetime import date

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import EnrollmentStatus
from app.db.models import Institution, Student
from app.repositories import enrollments as enrollments_repo
from app.schemas.certificate import CertificatePeriodPublic

# Certificado generado al vuelo en cada descarga (no se persiste en
# FileStorage como los boletines) — el token firmado carga los datos
# necesarios para regenerarlo, en vez de una key de storage.
CERTIFICATE_DOWNLOAD_SALT = "certificate-download"
CERTIFICATE_DOWNLOAD_TTL_SECONDS = 600

# Un "año cursado" da derecho a certificado tanto si se completó
# (MATRICULADO) como si el estudiante se retiró a mitad de año
# (RETIRADO) — decisión de negocio confirmada explícitamente, no aplica
# a PRE_MATRICULA/PENDIENTE/CANCELADO (nunca llegaron a cursarse).
ELIGIBLE_STATUSES = {EnrollmentStatus.MATRICULADO, EnrollmentStatus.RETIRADO}

# Mismos valores hex que `--color-brand-turquoise-*`/`--color-brand-yellow-500`
# en frontend/app/globals.css — reportlab no puede leer variables CSS, así
# que se hardcodean acá. Si la paleta de marca cambia, actualizar ambos.
_TURQUOISE = colors.HexColor("#148b83")
_TURQUOISE_DARK = colors.HexColor("#0a4441")
_YELLOW = colors.HexColor("#ffc93c")
_GRAY = colors.HexColor("#4b5563")

_MONTHS_ES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]  # fmt: skip


class CertificateServiceError(Exception):
    pass


class CertificateNotAvailableError(CertificateServiceError):
    pass


def _format_date_es(value: date) -> str:
    return f"{value.day} de {_MONTHS_ES[value.month - 1]} de {value.year}"


async def list_certificate_periods(
    db: AsyncSession, student_id: int
) -> list[CertificatePeriodPublic]:
    rows = await enrollments_repo.list_for_student_with_grade(db, student_id)
    return [
        CertificatePeriodPublic(
            academic_year_id=year.id,
            year=year.year,
            grade_name=grade.name,
            start_date=year.start_date,
            end_date=year.end_date,
            status=enrollment.status.value,
        )
        for enrollment, year, grade in rows
        if enrollment.status in ELIGIBLE_STATUSES
    ]


async def generate_certificate_pdf(
    db: AsyncSession, *, student: Student, academic_year_id: int
) -> bytes:
    periods = await list_certificate_periods(db, student.id)
    period = next((p for p in periods if p.academic_year_id == academic_year_id), None)
    if period is None:
        raise CertificateNotAvailableError(
            "El estudiante no tiene un año académico elegible para certificado con ese id."
        )

    institution = await db.get(Institution, student.institution_id)
    assert institution is not None

    return _build_certificate_pdf(
        institution_name=institution.name,
        student_full_name=f"{student.first_name} {student.last_name}",
        doc_type=student.doc_type,
        doc_number=student.doc_number,
        grade_name=period.grade_name,
        year=period.year,
        start_date=period.start_date,
        end_date=period.end_date,
        status=period.status,
        issued_date=date.today(),
    )


def _draw_header(canvas: Canvas, doc: SimpleDocTemplate) -> None:
    """Insignia placeholder (círculo turquí + "H" amarilla) — mismo

    lenguaje visual que `frontend/components/Logo.tsx`. Reemplazar ambos
    juntos el día que exista el logo real de la institución.
    """
    canvas.saveState()
    width, height = letter

    canvas.setFillColor(_TURQUOISE)
    canvas.rect(0, height - 0.35 * cm, width, 0.35 * cm, stroke=0, fill=1)

    cx, cy, r = width / 2, height - 2.3 * cm, 0.9 * cm
    canvas.setFillColor(_TURQUOISE)
    canvas.circle(cx, cy, r, stroke=0, fill=1)
    canvas.setFillColor(_YELLOW)
    canvas.setFont("Helvetica-Bold", 20)
    canvas.drawCentredString(cx, cy - 7, "H")
    canvas.restoreState()


def _build_certificate_pdf(
    *,
    institution_name: str,
    student_full_name: str,
    doc_type: str | None,
    doc_number: str | None,
    grade_name: str,
    year: int,
    start_date: date,
    end_date: date,
    status: str,
    issued_date: date,
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=4 * cm,
        bottomMargin=3 * cm,
        leftMargin=2.5 * cm,
        rightMargin=2.5 * cm,
    )

    institution_style = ParagraphStyle(
        "institution", fontName="Helvetica-Bold", fontSize=16,
        alignment=TA_CENTER, textColor=_TURQUOISE_DARK, spaceAfter=4,
    )  # fmt: skip
    title_style = ParagraphStyle(
        "title", fontName="Helvetica-Bold", fontSize=18,
        alignment=TA_CENTER, textColor=_TURQUOISE, spaceBefore=10, spaceAfter=18,
    )  # fmt: skip
    body_style = ParagraphStyle(
        "body", fontName="Helvetica", fontSize=12, leading=20,
        alignment=TA_JUSTIFY, textColor=_GRAY,
    )  # fmt: skip
    issued_style = ParagraphStyle("issued", parent=body_style, spaceBefore=24)
    signature_style = ParagraphStyle(
        "signature", fontName="Helvetica", fontSize=11,
        alignment=TA_CENTER, textColor=_GRAY, spaceBefore=60,
    )  # fmt: skip

    doc_label = (
        f"{doc_type} No. {doc_number}"
        if doc_type and doc_number
        else "documento no registrado en el sistema"
    )
    date_range = f"{_format_date_es(start_date)} al {_format_date_es(end_date)}"

    if status == EnrollmentStatus.RETIRADO.value:
        period_sentence = (
            f"cursó parcialmente el año académico {year} ({date_range}) en el grado "
            f"<b>{grade_name}</b>, hasta su retiro."
        )
    else:
        period_sentence = (
            f"cursó y estuvo matriculado(a) durante el año académico {year} ({date_range}) "
            f"en el grado <b>{grade_name}</b>."
        )

    body_text = (
        f"La institución <b>{institution_name}</b> hace constar que el/la estudiante "
        f"<b>{student_full_name}</b>, identificado(a) con {doc_label}, {period_sentence}"
    )

    story = [
        Paragraph(institution_name, institution_style),
        HRFlowable(width="100%", thickness=1, color=_YELLOW, spaceAfter=14),
        Paragraph("CONSTANCIA DE ESTUDIOS", title_style),
        Paragraph(body_text, body_style),
        Paragraph(
            f"Se expide la presente constancia a solicitud del interesado, "
            f"el {_format_date_es(issued_date)}.",
            issued_style,
        ),
        Paragraph(f"____________________<br/>Dirección — {institution_name}", signature_style),
    ]

    doc.build(story, onFirstPage=_draw_header, onLaterPages=_draw_header)
    return buffer.getvalue()
