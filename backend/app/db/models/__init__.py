"""Importar todos los modelos aquí para que `Base.metadata` (y por lo tanto

Alembic autogenerate) los detecte, sin depender del orden de importación en
el resto de la app.
"""

from app.db.models.academic import Report
from app.db.models.audit import AuditLog
from app.db.models.billing import DiscountSurcharge, Payment, PaymentConcept, TuitionCharge
from app.db.models.enrollment import DocumentType, Enrollment, EnrollmentDocument
from app.db.models.events import Event, EventCourse
from app.db.models.grading import Score, Subject, TeacherAssignment
from app.db.models.institution import AcademicPeriod, AcademicYear, Course, Grade, Institution
from app.db.models.media import Album, AlbumCourse, Media
from app.db.models.messaging import Conversation, ConversationParticipant, Message, MessageRead
from app.db.models.notifications import Notification
from app.db.models.people import Guardian, Student, StudentGuardian
from app.db.models.rbac import Permission, Role, RolePermission
from app.db.models.settings import Setting
from app.db.models.user import User

__all__ = [
    "AcademicPeriod",
    "AcademicYear",
    "Album",
    "AlbumCourse",
    "AuditLog",
    "Conversation",
    "ConversationParticipant",
    "Course",
    "DiscountSurcharge",
    "DocumentType",
    "Enrollment",
    "EnrollmentDocument",
    "Event",
    "EventCourse",
    "Grade",
    "Guardian",
    "Institution",
    "Media",
    "Message",
    "MessageRead",
    "Notification",
    "Payment",
    "PaymentConcept",
    "Permission",
    "Report",
    "Role",
    "RolePermission",
    "Score",
    "Setting",
    "Student",
    "StudentGuardian",
    "Subject",
    "TeacherAssignment",
    "TuitionCharge",
    "User",
]
