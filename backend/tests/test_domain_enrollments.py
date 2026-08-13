from app.db.enums import EnrollmentStatus
from app.domain.enrollments import can_transition


def test_can_transition_pre_matricula_to_pendiente() -> None:
    assert can_transition(EnrollmentStatus.PRE_MATRICULA, EnrollmentStatus.PENDIENTE) is True


def test_can_transition_pre_matricula_to_matriculado() -> None:
    assert can_transition(EnrollmentStatus.PRE_MATRICULA, EnrollmentStatus.MATRICULADO) is True


def test_can_transition_pendiente_to_matriculado() -> None:
    assert can_transition(EnrollmentStatus.PENDIENTE, EnrollmentStatus.MATRICULADO) is True


def test_can_transition_matriculado_to_retirado() -> None:
    assert can_transition(EnrollmentStatus.MATRICULADO, EnrollmentStatus.RETIRADO) is True


def test_can_transition_rejects_matriculado_to_pendiente() -> None:
    """Nunca se "des-matricula" hacia atrás — solo hacia RETIRADO."""
    assert can_transition(EnrollmentStatus.MATRICULADO, EnrollmentStatus.PENDIENTE) is False


def test_can_transition_rejects_terminal_cancelado() -> None:
    assert can_transition(EnrollmentStatus.CANCELADO, EnrollmentStatus.MATRICULADO) is False


def test_can_transition_rejects_terminal_retirado() -> None:
    assert can_transition(EnrollmentStatus.RETIRADO, EnrollmentStatus.MATRICULADO) is False


def test_can_transition_rejects_same_state() -> None:
    assert can_transition(EnrollmentStatus.PENDIENTE, EnrollmentStatus.PENDIENTE) is False
