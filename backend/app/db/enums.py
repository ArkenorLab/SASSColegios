import enum


class InstitutionType(str, enum.Enum):
    GUARDERIA = "GUARDERIA"
    COLEGIO = "COLEGIO"


class InstitutionStatus(str, enum.Enum):
    ACTIVA = "ACTIVA"
    SUSPENDIDA = "SUSPENDIDA"


class BillingMode(str, enum.Enum):
    PRIVADA = "PRIVADA"
    PUBLICA = "PUBLICA"


class UserStatus(str, enum.Enum):
    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"
    BLOQUEADO = "BLOQUEADO"


class StudentStatus(str, enum.Enum):
    PREINSCRITO = "PREINSCRITO"
    MATRICULADO = "MATRICULADO"
    ACTIVO = "ACTIVO"
    SUSPENDIDO = "SUSPENDIDO"
    RETIRADO = "RETIRADO"
    GRADUADO = "GRADUADO"


class GuardianRelationshipType(str, enum.Enum):
    PADRE = "PADRE"
    MADRE = "MADRE"
    ACUDIENTE = "ACUDIENTE"
    OTRO = "OTRO"


class EnrollmentStatus(str, enum.Enum):
    PRE_MATRICULA = "PRE_MATRICULA"
    PENDIENTE = "PENDIENTE"
    MATRICULADO = "MATRICULADO"
    CANCELADO = "CANCELADO"
    RETIRADO = "RETIRADO"


class DocumentRequirement(str, enum.Enum):
    OBLIGATORIO = "OBLIGATORIO"
    OPCIONAL = "OPCIONAL"


class EnrollmentDocumentStatus(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    SUBIDO = "SUBIDO"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"


class PaymentConceptType(str, enum.Enum):
    MATRICULA = "MATRICULA"
    MENSUALIDAD = "MENSUALIDAD"
    OTRO = "OTRO"


class TuitionChargeStatus(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    PAGADA = "PAGADA"
    VENCIDA = "VENCIDA"
    PARCIAL = "PARCIAL"
    ANULADA = "ANULADA"


class PaymentStatus(str, enum.Enum):
    ACTIVO = "ACTIVO"
    ANULADO = "ANULADO"


class AdjustmentType(str, enum.Enum):
    DESCUENTO = "DESCUENTO"
    RECARGO = "RECARGO"


class EventVisibility(str, enum.Enum):
    PUBLICO = "PUBLICO"
    SOLO_PADRES = "SOLO_PADRES"
    CURSOS_ESPECIFICOS = "CURSOS_ESPECIFICOS"


class EventStatus(str, enum.Enum):
    PROGRAMADO = "PROGRAMADO"
    CANCELADO = "CANCELADO"
    FINALIZADO = "FINALIZADO"


class AlbumPrivacy(str, enum.Enum):
    PUBLICO = "PUBLICO"
    SOLO_PADRES = "SOLO_PADRES"
    CURSOS_ESPECIFICOS = "CURSOS_ESPECIFICOS"


class MediaType(str, enum.Enum):
    FOTO = "FOTO"
    VIDEO = "VIDEO"


class AuditResult(str, enum.Enum):
    EXITO = "EXITO"
    FALLO = "FALLO"


class ConversationKind(str, enum.Enum):
    """Los 4 pares de mensajería de la sección 22 del requerimiento (Fase

    41 agrega los 3 marcados "posteriormente"). `DIRECTOR_PADRE`/
    `DIRECTOR_DOCENTE` son "de rol": el lado Dirección nunca se guarda
    como participante, cualquier DIRECTOR de la institución responde
    (ver `ConversationParticipant.counterpart_user_id`, siempre nulo acá).
    `DOCENTE_PADRE`/`DOCENTE_ESTUDIANTE` son pares específicos entre dos
    personas concretas, no entre un rol y una persona.
    """

    DIRECTOR_PADRE = "DIRECTOR_PADRE"
    DIRECTOR_DOCENTE = "DIRECTOR_DOCENTE"
    DOCENTE_PADRE = "DOCENTE_PADRE"
    DOCENTE_ESTUDIANTE = "DOCENTE_ESTUDIANTE"


# Kinds "de rol": Dirección nunca se guarda como participante, cualquier
# DIRECTOR de la institución responde — usado tanto por el repositorio
# (filtrar la bandeja de un Director) como por el servicio (a quién avisar
# de un mensaje nuevo). Vive acá, no duplicado en cada módulo, porque es
# una regla de negocio, no un detalle de implementación de uno solo.
DIRECTOR_CONVERSATION_KINDS = (ConversationKind.DIRECTOR_PADRE, ConversationKind.DIRECTOR_DOCENTE)
