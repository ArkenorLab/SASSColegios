from app.db.enums import EventStatus
from app.domain.events import can_transition


def test_can_transition_programado_to_cancelado() -> None:
    assert can_transition(EventStatus.PROGRAMADO, EventStatus.CANCELADO) is True


def test_can_transition_programado_to_finalizado() -> None:
    assert can_transition(EventStatus.PROGRAMADO, EventStatus.FINALIZADO) is True


def test_can_transition_rejects_terminal_cancelado() -> None:
    assert can_transition(EventStatus.CANCELADO, EventStatus.PROGRAMADO) is False


def test_can_transition_rejects_terminal_finalizado() -> None:
    assert can_transition(EventStatus.FINALIZADO, EventStatus.PROGRAMADO) is False


def test_can_transition_rejects_same_state() -> None:
    assert can_transition(EventStatus.PROGRAMADO, EventStatus.PROGRAMADO) is False
