from app.db.enums import EventStatus

# Máquina de estados de un evento (sección 11/23 del requerimiento, Fase 12).
# PROGRAMADO es el único estado desde el que se puede avanzar; CANCELADO y
# FINALIZADO son terminales — un evento cancelado o ya finalizado no se
# "reabre", se crea uno nuevo si aplica.
ALLOWED_STATUS_TRANSITIONS: dict[EventStatus, set[EventStatus]] = {
    EventStatus.PROGRAMADO: {EventStatus.CANCELADO, EventStatus.FINALIZADO},
    EventStatus.CANCELADO: set(),
    EventStatus.FINALIZADO: set(),
}


def can_transition(current: EventStatus, target: EventStatus) -> bool:
    if current == target:
        return False
    return target in ALLOWED_STATUS_TRANSITIONS.get(current, set())
