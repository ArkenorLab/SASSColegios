"""Endpoints de estructura académica: años, grados, cursos, períodos."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import DBSession, require_permission
from app.db.models import User
from app.schemas.academic import (
    AcademicPeriodCreate,
    AcademicPeriodResponse,
    AcademicPeriodUpdate,
    AcademicYearCreate,
    AcademicYearResponse,
    AcademicYearUpdate,
    CourseCreate,
    CourseResponse,
    CourseUpdate,
    GradeCreate,
    GradeResponse,
    GradeUpdate,
)
from app.services.academic import AcademicService

router = APIRouter(prefix="/academic", tags=["academic"])


def _get_service(db: DBSession) -> AcademicService:
    return AcademicService(db=db)


# ── Academic Years ──
@router.post("/years", response_model=AcademicYearResponse, status_code=status.HTTP_201_CREATED)
async def create_year(
    data: AcademicYearCreate,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> AcademicYearResponse:
    service = _get_service(db)
    year = await service.create_year(data, current_user.institution_id)
    return AcademicYearResponse.model_validate(year)


@router.get("/years", response_model=list[AcademicYearResponse])
async def list_years(
    current_user: User = Depends(require_permission("courses:read")),
    db: DBSession = Depends(),
) -> list[AcademicYearResponse]:
    service = _get_service(db)
    years = await service.list_years(current_user.institution_id)
    return [AcademicYearResponse.model_validate(y) for y in years]


@router.get("/years/{year_id}", response_model=AcademicYearResponse)
async def get_year(
    year_id: int,
    current_user: User = Depends(require_permission("courses:read")),
    db: DBSession = Depends(),
) -> AcademicYearResponse:
    service = _get_service(db)
    year = await service.get_year(year_id, current_user.institution_id)
    if year is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Año académico no encontrado")
    return AcademicYearResponse.model_validate(year)


@router.put("/years/{year_id}", response_model=AcademicYearResponse)
async def update_year(
    year_id: int,
    data: AcademicYearUpdate,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> AcademicYearResponse:
    service = _get_service(db)
    year = await service.update_year(year_id, current_user.institution_id, data)
    if year is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Año académico no encontrado")
    return AcademicYearResponse.model_validate(year)


@router.delete("/years/{year_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_year(
    year_id: int,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> None:
    service = _get_service(db)
    ok = await service.delete_year(year_id, current_user.institution_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Año académico no encontrado")


# ── Grades ──
@router.post("/grades", response_model=GradeResponse, status_code=status.HTTP_201_CREATED)
async def create_grade(
    data: GradeCreate,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> GradeResponse:
    service = _get_service(db)
    grade = await service.create_grade(data, current_user.institution_id)
    return GradeResponse.model_validate(grade)


@router.get("/grades", response_model=list[GradeResponse])
async def list_grades(
    current_user: User = Depends(require_permission("courses:read")),
    db: DBSession = Depends(),
) -> list[GradeResponse]:
    service = _get_service(db)
    grades = await service.list_grades(current_user.institution_id)
    return [GradeResponse.model_validate(g) for g in grades]


@router.get("/grades/{grade_id}", response_model=GradeResponse)
async def get_grade(
    grade_id: int,
    current_user: User = Depends(require_permission("courses:read")),
    db: DBSession = Depends(),
) -> GradeResponse:
    service = _get_service(db)
    grade = await service.get_grade(grade_id, current_user.institution_id)
    if grade is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grado no encontrado")
    return GradeResponse.model_validate(grade)


@router.put("/grades/{grade_id}", response_model=GradeResponse)
async def update_grade(
    grade_id: int,
    data: GradeUpdate,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> GradeResponse:
    service = _get_service(db)
    grade = await service.update_grade(grade_id, current_user.institution_id, data)
    if grade is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grado no encontrado")
    return GradeResponse.model_validate(grade)


@router.delete("/grades/{grade_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_grade(
    grade_id: int,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> None:
    service = _get_service(db)
    ok = await service.delete_grade(grade_id, current_user.institution_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grado no encontrado")


# ── Courses ──
@router.post("/courses", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
async def create_course(
    data: CourseCreate,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> CourseResponse:
    service = _get_service(db)
    course = await service.create_course(data, current_user.institution_id)
    return CourseResponse.model_validate(course)


@router.get("/courses", response_model=list[CourseResponse])
async def list_courses(
    grade_id: int | None = None,
    year_id: int | None = None,
    current_user: User = Depends(require_permission("courses:read")),
    db: DBSession = Depends(),
) -> list[CourseResponse]:
    service = _get_service(db)
    courses = await service.list_courses(
        current_user.institution_id, grade_id=grade_id, year_id=year_id
    )
    return [CourseResponse.model_validate(c) for c in courses]


@router.get("/courses/{course_id}", response_model=CourseResponse)
async def get_course(
    course_id: int,
    current_user: User = Depends(require_permission("courses:read")),
    db: DBSession = Depends(),
) -> CourseResponse:
    service = _get_service(db)
    course = await service.get_course(course_id, current_user.institution_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Curso no encontrado")
    return CourseResponse.model_validate(course)


@router.put("/courses/{course_id}", response_model=CourseResponse)
async def update_course(
    course_id: int,
    data: CourseUpdate,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> CourseResponse:
    service = _get_service(db)
    course = await service.update_course(course_id, current_user.institution_id, data)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Curso no encontrado")
    return CourseResponse.model_validate(course)


@router.delete("/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_course(
    course_id: int,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> None:
    service = _get_service(db)
    ok = await service.delete_course(course_id, current_user.institution_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Curso no encontrado")


# ── Academic Periods ──
@router.post("/periods", response_model=AcademicPeriodResponse, status_code=status.HTTP_201_CREATED)
async def create_period(
    data: AcademicPeriodCreate,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> AcademicPeriodResponse:
    service = _get_service(db)
    period = await service.create_period(data, current_user.institution_id)
    return AcademicPeriodResponse.model_validate(period)


@router.get("/periods", response_model=list[AcademicPeriodResponse])
async def list_periods(
    year_id: int | None = None,
    current_user: User = Depends(require_permission("courses:read")),
    db: DBSession = Depends(),
) -> list[AcademicPeriodResponse]:
    service = _get_service(db)
    periods = await service.list_periods(current_user.institution_id, year_id=year_id)
    return [AcademicPeriodResponse.model_validate(p) for p in periods]


@router.get("/periods/{period_id}", response_model=AcademicPeriodResponse)
async def get_period(
    period_id: int,
    current_user: User = Depends(require_permission("courses:read")),
    db: DBSession = Depends(),
) -> AcademicPeriodResponse:
    service = _get_service(db)
    period = await service.get_period(period_id, current_user.institution_id)
    if period is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Período académico no encontrado")
    return AcademicPeriodResponse.model_validate(period)


@router.put("/periods/{period_id}", response_model=AcademicPeriodResponse)
async def update_period(
    period_id: int,
    data: AcademicPeriodUpdate,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> AcademicPeriodResponse:
    service = _get_service(db)
    period = await service.update_period(period_id, current_user.institution_id, data)
    if period is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Período académico no encontrado")
    return AcademicPeriodResponse.model_validate(period)


@router.delete("/periods/{period_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_period(
    period_id: int,
    current_user: User = Depends(require_permission("courses:write")),
    db: DBSession = Depends(),
) -> None:
    service = _get_service(db)
    ok = await service.delete_period(period_id, current_user.institution_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Período académico no encontrado")