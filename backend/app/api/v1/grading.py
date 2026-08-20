from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user, require_institution_id, require_permission
from app.db.models import User
from app.db.session import get_db
from app.repositories import grading as grading_repo
from app.repositories import students as students_repo
from app.repositories import users as users_repo
from app.schemas.grading import (
    RosterEntryPublic,
    ScoreCreate,
    ScorePublic,
    SubjectCreate,
    SubjectPublic,
    SubjectScorePublic,
    TeacherAssignmentCreate,
    TeacherAssignmentPublic,
)
from app.services import grading as grading_service
from app.services.authorization import user_can_view_student

router = APIRouter(tags=["grading"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/subjects", response_model=SubjectPublic, status_code=status.HTTP_201_CREATED)
async def create_subject(
    payload: SubjectCreate,
    request: Request,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> SubjectPublic:
    try:
        subject = await grading_service.create_subject(
            db,
            institution_id=require_institution_id(user),
            name=payload.name,
            actor=user,
            ip_address=_client_ip(request),
        )
    except grading_service.SubjectNameTakenError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return SubjectPublic.from_model(subject)


@router.get("/subjects", response_model=list[SubjectPublic])
async def list_subjects(
    user: User = Depends(require_permission("academic:read")),
    db: AsyncSession = Depends(get_db),
) -> list[SubjectPublic]:
    subjects = await grading_service.list_subjects(db, require_institution_id(user))
    return [SubjectPublic.from_model(s) for s in subjects]


@router.post(
    "/teacher-assignments",
    response_model=TeacherAssignmentPublic,
    status_code=status.HTTP_201_CREATED,
)
async def create_teacher_assignment(
    payload: TeacherAssignmentCreate,
    request: Request,
    user: User = Depends(require_permission("academic:write")),
    db: AsyncSession = Depends(get_db),
) -> TeacherAssignmentPublic:
    try:
        assignment = await grading_service.assign_teacher(
            db,
            institution_id=require_institution_id(user),
            course_id=payload.course_id,
            subject_id=payload.subject_id,
            teacher_user_id=payload.teacher_user_id,
            actor=user,
            ip_address=_client_ip(request),
        )
    except grading_service.TeacherAssignmentError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    # Recargar con `subject` precargado (ver comentario en la Fase 12 sobre
    # `MissingGreenlet` al leer una relación no precargada dentro de un
    # `AsyncSession`) — `assign_teacher` puede devolver un registro ya
    # existente (idempotente) que sí lo trae, o uno recién creado que no.
    reloaded = await grading_repo.get_teacher_assignment(
        db,
        course_id=assignment.course_id,
        subject_id=assignment.subject_id,
        teacher_user_id=assignment.teacher_user_id,
    )
    assert reloaded is not None
    teacher = await users_repo.get_by_id(db, reloaded.teacher_user_id)
    assert teacher is not None
    return TeacherAssignmentPublic.from_model(reloaded, teacher_email=teacher.email)


@router.get("/teacher-assignments/me", response_model=list[TeacherAssignmentPublic])
async def list_my_teacher_assignments(
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[TeacherAssignmentPublic]:
    """Autoescopado a propósito, sin permiso de dominio: un Docente ve sus

    propias asignaciones para armar su vista de "mis cursos y materias",
    sin necesitar `academic:read` (que hoy no tiene, ver
    `app.services.roles.DEFAULT_ROLE_PERMISSIONS`).
    """
    assignments = await grading_service.list_my_assignments(db, user.id)
    return [TeacherAssignmentPublic.from_model(a, teacher_email=user.email) for a in assignments]


@router.get("/teacher-assignments", response_model=list[TeacherAssignmentPublic])
async def list_teacher_assignments(
    course_id: int | None = None,
    user: User = Depends(require_permission("academic:read")),
    db: AsyncSession = Depends(get_db),
) -> list[TeacherAssignmentPublic]:
    rows = await grading_service.list_assignments(
        db, require_institution_id(user), course_id=course_id
    )
    return [
        TeacherAssignmentPublic.from_model(assignment, teacher_email=email)
        for assignment, email in rows
    ]


@router.get(
    "/courses/{course_id}/subjects/{subject_id}/roster", response_model=list[RosterEntryPublic]
)
async def get_roster(
    course_id: int,
    subject_id: int,
    academic_period_id: int,
    user: User = Depends(require_permission("scores:read")),
    db: AsyncSession = Depends(get_db),
) -> list[RosterEntryPublic]:
    try:
        roster = await grading_service.get_roster_with_scores(
            db,
            course_id=course_id,
            subject_id=subject_id,
            academic_period_id=academic_period_id,
            actor=user,
        )
    except grading_service.GradeDeniedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    return [RosterEntryPublic.from_model(student, score) for student, score in roster]


@router.post("/scores", response_model=ScorePublic, status_code=status.HTTP_201_CREATED)
async def create_or_update_score(
    payload: ScoreCreate,
    request: Request,
    user: User = Depends(require_permission("scores:write")),
    db: AsyncSession = Depends(get_db),
) -> ScorePublic:
    student = await students_repo.get_by_id(db, require_institution_id(user), payload.student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    try:
        score = await grading_service.set_score(
            db,
            student=student,
            subject_id=payload.subject_id,
            academic_period_id=payload.academic_period_id,
            value=payload.value,
            comments=payload.comments,
            actor=user,
            ip_address=_client_ip(request),
        )
    except grading_service.GradeDeniedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except grading_service.NoEnrollmentForPeriodError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return ScorePublic.from_model(score)


@router.get("/students/{student_id}/scores", response_model=list[SubjectScorePublic])
async def list_student_scores(
    student_id: int,
    user: User = Depends(require_permission("scores:read")),
    db: AsyncSession = Depends(get_db),
) -> list[SubjectScorePublic]:
    student = await students_repo.get_by_id(db, require_institution_id(user), student_id)
    if student is None or not await user_can_view_student(db, user, student):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado.")

    scores = await grading_service.list_scores_for_student(db, student_id)
    return [SubjectScorePublic.from_model(s) for s in scores]
