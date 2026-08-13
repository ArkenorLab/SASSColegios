from app.db.enums import EnrollmentStatus

# CANCELADO y RETIRADO son terminales (sección 13 del requerimiento: el
# historial de matrículas se conserva siempre, nunca se reabre un año ya
# cerrado — un reingreso crea una matrícula nueva en otro año académico).
ALLOWED_STATUS_TRANSITIONS: dict[EnrollmentStatus, set[EnrollmentStatus]] = {
    EnrollmentStatus.PRE_MATRICULA: {
        EnrollmentStatus.PENDIENTE,
        EnrollmentStatus.MATRICULADO,
        EnrollmentStatus.CANCELADO,
    },
    EnrollmentStatus.PENDIENTE: {EnrollmentStatus.MATRICULADO, EnrollmentStatus.CANCELADO},
    EnrollmentStatus.MATRICULADO: {EnrollmentStatus.RETIRADO},
    EnrollmentStatus.CANCELADO: set(),
    EnrollmentStatus.RETIRADO: set(),
}


def can_transition(current: EnrollmentStatus, target: EnrollmentStatus) -> bool:
    if current == target:
        return False
    return target in ALLOWED_STATUS_TRANSITIONS.get(current, set())
