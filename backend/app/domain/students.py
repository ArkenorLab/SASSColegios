from datetime import date

from app.db.enums import StudentStatus

# Máquina de estados de un estudiante (sección 11 del requerimiento). RETIRADO
# y GRADUADO son estados terminales: un reingreso se modela creando una nueva
# matrícula (Fase 7), nunca reabriendo el estado directamente.
ALLOWED_STATUS_TRANSITIONS: dict[StudentStatus, set[StudentStatus]] = {
    StudentStatus.PREINSCRITO: {StudentStatus.MATRICULADO, StudentStatus.RETIRADO},
    StudentStatus.MATRICULADO: {StudentStatus.ACTIVO, StudentStatus.RETIRADO},
    StudentStatus.ACTIVO: {
        StudentStatus.SUSPENDIDO,
        StudentStatus.RETIRADO,
        StudentStatus.GRADUADO,
    },
    StudentStatus.SUSPENDIDO: {StudentStatus.ACTIVO, StudentStatus.RETIRADO},
    StudentStatus.RETIRADO: set(),
    StudentStatus.GRADUADO: set(),
}


def can_transition(current: StudentStatus, target: StudentStatus) -> bool:
    if current == target:
        return False
    return target in ALLOWED_STATUS_TRANSITIONS.get(current, set())


def calculate_age(birth_date: date, *, today: date | None = None) -> int:
    reference = today or date.today()
    age = reference.year - birth_date.year
    if (reference.month, reference.day) < (birth_date.month, birth_date.day):
        age -= 1
    return age


def _safe_replace_year(value: date, year: int) -> date:
    try:
        return value.replace(year=year)
    except ValueError:
        # 29 de febrero de un año bisiesto cayendo en un año que no lo es.
        return value.replace(month=2, day=28, year=year)


def age_range_to_birth_date_bounds(
    min_age: int | None, max_age: int | None, *, today: date | None = None
) -> tuple[date | None, date | None]:
    """Convierte un rango de edad en el filtro de búsqueda (sección 37) a

    límites de `birth_date`. Devuelve `(birth_date_gt, birth_date_lte)`,
    ambos opcionales.
    """
    reference = today or date.today()

    birth_date_lte = (
        _safe_replace_year(reference, reference.year - min_age) if min_age is not None else None
    )
    birth_date_gt = (
        _safe_replace_year(reference, reference.year - max_age - 1) if max_age is not None else None
    )

    return birth_date_gt, birth_date_lte
