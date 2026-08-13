from datetime import date

from app.db.enums import StudentStatus
from app.domain.students import age_range_to_birth_date_bounds, calculate_age, can_transition


def test_calculate_age_before_birthday_this_year() -> None:
    assert calculate_age(date(2020, 12, 31), today=date(2026, 1, 1)) == 5


def test_calculate_age_on_birthday() -> None:
    assert calculate_age(date(2020, 6, 15), today=date(2026, 6, 15)) == 6


def test_can_transition_allows_preinscrito_to_matriculado() -> None:
    assert can_transition(StudentStatus.PREINSCRITO, StudentStatus.MATRICULADO) is True


def test_can_transition_rejects_skipping_states() -> None:
    assert can_transition(StudentStatus.PREINSCRITO, StudentStatus.ACTIVO) is False


def test_can_transition_rejects_terminal_state_changes() -> None:
    assert can_transition(StudentStatus.RETIRADO, StudentStatus.ACTIVO) is False


def test_can_transition_rejects_same_state() -> None:
    assert can_transition(StudentStatus.ACTIVO, StudentStatus.ACTIVO) is False


def test_age_range_to_birth_date_bounds_min_age_only() -> None:
    birth_date_gt, birth_date_lte = age_range_to_birth_date_bounds(
        min_age=5, max_age=None, today=date(2026, 6, 15)
    )
    assert birth_date_gt is None
    assert birth_date_lte == date(2021, 6, 15)


def test_age_range_to_birth_date_bounds_max_age_only() -> None:
    birth_date_gt, birth_date_lte = age_range_to_birth_date_bounds(
        min_age=None, max_age=5, today=date(2026, 6, 15)
    )
    assert birth_date_gt == date(2020, 6, 15)
    assert birth_date_lte is None
