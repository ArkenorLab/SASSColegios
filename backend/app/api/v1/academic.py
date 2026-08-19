from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_institution_id, require_permission
from app.db.models import User
from app.db.session import get_db
from app.repositories import academic as academic_repo
from app.schemas.academic import (
    AcademicPeriodCreate,
    AcademicPeriodPublic,
    AcademicYearCreate,
    AcademicYearPublic,
    CourseCreate,
    CoursePublic,
    CourseUpdate,
    DocumentTypeCreate,
    DocumentTypePublic,
    DocumentTypeUpdate,
    GradeCreate,
    GradePublic,
    GradeUpdate,
)
from app.services import academic as academic_service

router = APIRouter(tags=["academic"])


@router.post(
    "/academic-years", response_model=AcademicYearPublic, status_code=status.HTTP_201_CREATED
)
async def create_academic_year(
    payload: AcademicYearCreate,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> AcademicYearPublic:
    try:
        academic_year = await academic_service.create_academic_year(
            db, institution_id=require_institution_id(user), fields=payload.model_dump()
        )
    except academic_service.DuplicateAcademicYearError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return AcademicYearPublic.from_model(academic_year)


@router.get("/academic-years", response_model=list[AcademicYearPublic])
async def list_academic_years(
    user: User = Depends(require_permission("academic:read")), db: AsyncSession = Depends(get_db)
) -> list[AcademicYearPublic]:
    years = await academic_repo.list_academic_years(db, require_institution_id(user))
    return [AcademicYearPublic.from_model(y) for y in years]


@router.post("/academic-years/{year_id}/set-current", response_model=AcademicYearPublic)
async def set_current_academic_year(
    year_id: int,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> AcademicYearPublic:
    academic_year = await academic_repo.get_academic_year(db, require_institution_id(user), year_id)
    if academic_year is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Año académico no encontrado.")
    academic_year = await academic_service.set_current_academic_year(
        db, academic_year=academic_year
    )
    return AcademicYearPublic.from_model(academic_year)


@router.post(
    "/academic-years/{year_id}/periods",
    response_model=AcademicPeriodPublic,
    status_code=status.HTTP_201_CREATED,
)
async def create_period(
    year_id: int,
    payload: AcademicPeriodCreate,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> AcademicPeriodPublic:
    academic_year = await academic_repo.get_academic_year(db, require_institution_id(user), year_id)
    if academic_year is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Año académico no encontrado.")
    period = await academic_service.create_period(
        db, academic_year=academic_year, fields=payload.model_dump()
    )
    return AcademicPeriodPublic.from_model(period)


@router.get("/academic-years/{year_id}/periods", response_model=list[AcademicPeriodPublic])
async def list_periods(
    year_id: int,
    user: User = Depends(require_permission("academic:read")),
    db: AsyncSession = Depends(get_db),
) -> list[AcademicPeriodPublic]:
    academic_year = await academic_repo.get_academic_year(db, require_institution_id(user), year_id)
    if academic_year is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Año académico no encontrado.")
    periods = await academic_repo.list_periods(db, year_id)
    return [AcademicPeriodPublic.from_model(p) for p in periods]


@router.post("/grades", response_model=GradePublic, status_code=status.HTTP_201_CREATED)
async def create_grade(
    payload: GradeCreate,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> GradePublic:
    try:
        grade = await academic_service.create_grade(
            db, institution_id=require_institution_id(user), fields=payload.model_dump()
        )
    except academic_service.DuplicateGradeError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return GradePublic.from_model(grade)


@router.get("/grades", response_model=list[GradePublic])
async def list_grades(
    user: User = Depends(require_permission("academic:read")), db: AsyncSession = Depends(get_db)
) -> list[GradePublic]:
    grades = await academic_repo.list_grades(db, require_institution_id(user))
    return [GradePublic.from_model(g) for g in grades]


@router.patch("/grades/{grade_id}", response_model=GradePublic)
async def update_grade(
    grade_id: int,
    payload: GradeUpdate,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> GradePublic:
    grade = await academic_repo.get_grade(db, require_institution_id(user), grade_id)
    if grade is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grado no encontrado.")
    grade = await academic_service.update_grade(
        db, grade=grade, fields=payload.model_dump(exclude_unset=True)
    )
    return GradePublic.from_model(grade)


@router.post("/courses", response_model=CoursePublic, status_code=status.HTTP_201_CREATED)
async def create_course(
    payload: CourseCreate,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> CoursePublic:
    grade = await academic_repo.get_grade(db, require_institution_id(user), payload.grade_id)
    if grade is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grado no encontrado.")
    academic_year = await academic_repo.get_academic_year(
        db, require_institution_id(user), payload.academic_year_id
    )
    if academic_year is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Año académico no encontrado.")

    try:
        course = await academic_service.create_course(
            db,
            grade=grade,
            academic_year=academic_year,
            fields=payload.model_dump(exclude={"grade_id", "academic_year_id"}),
        )
    except academic_service.DuplicateCourseError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return CoursePublic.from_model(course)


@router.get("/courses", response_model=list[CoursePublic])
async def list_courses(
    academic_year_id: int | None = None,
    grade_id: int | None = None,
    user: User = Depends(require_permission("academic:read")),
    db: AsyncSession = Depends(get_db),
) -> list[CoursePublic]:
    courses = await academic_repo.list_courses(
        db,
        institution_id=require_institution_id(user),
        academic_year_id=academic_year_id,
        grade_id=grade_id,
    )
    return [CoursePublic.from_model(c) for c in courses]


@router.patch("/courses/{course_id}", response_model=CoursePublic)
async def update_course(
    course_id: int,
    payload: CourseUpdate,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> CoursePublic:
    course = await academic_repo.get_course(db, require_institution_id(user), course_id)
    if course is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Curso no encontrado.")
    course = await academic_service.update_course(
        db, course=course, fields=payload.model_dump(exclude_unset=True)
    )
    return CoursePublic.from_model(course)


@router.post(
    "/document-types", response_model=DocumentTypePublic, status_code=status.HTTP_201_CREATED
)
async def create_document_type(
    payload: DocumentTypeCreate,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> DocumentTypePublic:
    document_type = await academic_service.create_document_type(
        db, institution_id=require_institution_id(user), fields=payload.model_dump()
    )
    return DocumentTypePublic.from_model(document_type)


@router.get("/document-types", response_model=list[DocumentTypePublic])
async def list_document_types(
    user: User = Depends(require_permission("academic:read")), db: AsyncSession = Depends(get_db)
) -> list[DocumentTypePublic]:
    document_types = await academic_repo.list_document_types(db, require_institution_id(user))
    return [DocumentTypePublic.from_model(d) for d in document_types]


@router.patch("/document-types/{document_type_id}", response_model=DocumentTypePublic)
async def update_document_type(
    document_type_id: int,
    payload: DocumentTypeUpdate,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> DocumentTypePublic:
    document_type = await academic_repo.get_document_type(
        db, require_institution_id(user), document_type_id
    )
    if document_type is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tipo de documento no encontrado.")
    document_type = await academic_service.update_document_type(
        db, document_type=document_type, fields=payload.model_dump(exclude_unset=True)
    )
    return DocumentTypePublic.from_model(document_type)
