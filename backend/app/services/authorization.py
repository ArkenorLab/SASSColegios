from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import AlbumPrivacy, EventVisibility
from app.db.models import (
    Album,
    Enrollment,
    Event,
    Permission,
    Report,
    RolePermission,
    Student,
    StudentGuardian,
    TuitionCharge,
    User,
)
from app.repositories import grading as grading_repo
from app.repositories import guardians as guardians_repo
from app.repositories import students as students_repo


async def role_has_permission(db: AsyncSession, role_id: int, code: str) -> bool:
    """RBAC evaluado en backend contra la base de datos, nunca confiando en

    lo que envía el frontend (ver SECURITY.md). Una consulta indexada barata:
    el volumen de roles/permisos es mínimo.
    """
    stmt = (
        select(RolePermission.role_id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(RolePermission.role_id == role_id, Permission.code == code)
        .limit(1)
    )
    result = await db.execute(stmt)
    return result.first() is not None


async def user_can_view_student(db: AsyncSession, user: User, student: Student) -> bool:
    """Primitiva anti-IDOR/BOLA (sección 19 del requerimiento).

    La decisión se toma por el ROL de la cuenta, nunca por si por casualidad
    existe (o no) un registro de `Guardian` vinculado — un padre sin
    `Guardian` todavía vinculado (por ejemplo, antes de que la Fase 6 termine
    de asociarlo) debe quedar SIN acceso, no con acceso total: lo contrario
    sería exactamente el bug de autorización que esta función existe para
    evitar.

    Roles de personal (hoy: Director) ya pasaron el permiso RBAC de
    `students:read` y pueden ver cualquier estudiante de su institución. Un
    acudiente (PADRE) solo puede ver a sus hijos, verificado contra
    `student_guardians` — nunca confiando en el `id` de la URL.

    Verifica `institution_id` por sí misma (Fase 26, hardening pendiente
    desde la auditoría de la Fase 25) en vez de asumir que el caller ya
    resolvió el `student` filtrado por institución — hoy todos los
    call-sites lo hacen bien, pero esta función ya no depende de que sigan
    haciéndolo.
    """
    if student.institution_id != user.institution_id:
        return False

    if user.role.name == "ESTUDIANTE":
        # Un estudiante logueado solo ve su propio registro — nunca "todos
        # los estudiantes de la institución" como el resto del personal
        # (Fase 38). Comparación directa contra `Student.user_id`, sin
        # tabla intermedia (a diferencia de PADRE↔Guardian↔Student).
        return student.user_id == user.id

    if user.role.name != "PADRE":
        return True

    guardian = await guardians_repo.get_by_user_id(db, user.id)
    if guardian is None:
        return False

    stmt = select(StudentGuardian.id).where(
        StudentGuardian.student_id == student.id, StudentGuardian.guardian_id == guardian.id
    )
    return (await db.execute(stmt)).first() is not None


async def user_can_view_enrollment(db: AsyncSession, user: User, enrollment: Enrollment) -> bool:
    """Misma primitiva anti-IDOR aplicada a una matrícula: se resuelve

    siempre a través del estudiante dueño de la matrícula — delegar en
    `user_can_view_student` es lo que le da gratis el hardening de
    `institution_id` de la Fase 26.
    """
    student = await db.get(Student, enrollment.student_id)
    if student is None:
        return False
    return await user_can_view_student(db, user, student)


async def user_can_view_charge(db: AsyncSession, user: User, charge: TuitionCharge) -> bool:
    """Misma primitiva anti-IDOR aplicada a una mensualidad: se resuelve

    siempre a través del estudiante dueño de la mensualidad — mismo
    hardening de `institution_id` heredado de `user_can_view_student`.
    """
    student = await db.get(Student, charge.student_id)
    if student is None:
        return False
    return await user_can_view_student(db, user, student)


async def user_can_view_report(db: AsyncSession, user: User, report: Report) -> bool:
    """Misma primitiva anti-IDOR aplicada a un boletín: se resuelve siempre

    a través del estudiante dueño del boletín — mismo hardening de
    `institution_id` heredado de `user_can_view_student`.
    """
    student = await db.get(Student, report.student_id)
    if student is None:
        return False
    return await user_can_view_student(db, user, student)


async def _guardian_has_child_in_courses(
    db: AsyncSession, guardian_id: int, course_ids: list[int]
) -> bool:
    """Para contenido con visibilidad `CURSOS_ESPECIFICOS` (eventos/galería):

    ¿el acudiente tiene al menos un hijo matriculado (no eliminado) en
    alguno de esos cursos? Nunca se autoriza por "todos los padres", solo
    por pertenencia real a un curso listado.
    """
    if not course_ids:
        return False
    stmt = (
        select(Enrollment.id)
        .join(Student, Student.id == Enrollment.student_id)
        .join(StudentGuardian, StudentGuardian.student_id == Student.id)
        .where(
            StudentGuardian.guardian_id == guardian_id,
            Enrollment.course_id.in_(course_ids),
            Enrollment.deleted_at.is_(None),
        )
        .limit(1)
    )
    return (await db.execute(stmt)).first() is not None


async def _student_enrolled_in_courses(
    db: AsyncSession, student_id: int, course_ids: list[int]
) -> bool:
    """Equivalente a `_guardian_has_child_in_courses` pero para el propio

    estudiante (Fase 38) — sin `JOIN` a `StudentGuardian`, el estudiante es
    el dueño directo de su matrícula.
    """
    if not course_ids:
        return False
    stmt = (
        select(Enrollment.id)
        .where(
            Enrollment.student_id == student_id,
            Enrollment.course_id.in_(course_ids),
            Enrollment.deleted_at.is_(None),
        )
        .limit(1)
    )
    return (await db.execute(stmt)).first() is not None


async def user_can_view_event(db: AsyncSession, user: User, event: Event) -> bool:
    """Personal (no PADRE/ESTUDIANTE) siempre ve todo. `PUBLICO` es visible

    para cualquiera sin excepción — es justamente lo que significa
    "público", no depende de tener un `Guardian` vinculado. `SOLO_PADRES`
    sí exige un `Guardian` vinculado (un padre sin vincular todavía no
    cuenta como "un padre" para este chequeo — mismo principio anti-BOLA
    que `user_can_view_student`, ver el incidente de la Fase 5 en
    SECURITY.md). `CURSOS_ESPECIFICOS` exige además un hijo matriculado en
    alguno de los cursos listados.

    Un ESTUDIANTE (Fase 38) sigue una regla distinta a la de PADRE:
    `SOLO_PADRES` significa literalmente "solo para padres" — un estudiante
    nunca lo cumple, sin importar su matrícula. Solo ve `PUBLICO` y
    `CURSOS_ESPECIFICOS` de su propio curso.

    Verifica `institution_id` por sí misma (mismo hardening que
    `user_can_view_student`) — ni siquiera un evento `PUBLICO` cruza el
    límite de institución.
    """
    if event.institution_id != user.institution_id:
        return False

    if user.role.name == "ESTUDIANTE":
        if event.visibility == EventVisibility.PUBLICO:
            return True
        if event.visibility == EventVisibility.SOLO_PADRES:
            return False
        student = await students_repo.get_by_user_id(db, user.id)
        if student is None:
            return False
        course_ids = [c.course_id for c in event.courses]
        return await _student_enrolled_in_courses(db, student.id, course_ids)

    if user.role.name != "PADRE":
        return True

    if event.visibility == EventVisibility.PUBLICO:
        return True

    guardian = await guardians_repo.get_by_user_id(db, user.id)
    if guardian is None:
        return False

    if event.visibility == EventVisibility.SOLO_PADRES:
        return True

    course_ids = [c.course_id for c in event.courses]
    return await _guardian_has_child_in_courses(db, guardian.id, course_ids)


async def user_can_view_album(db: AsyncSession, user: User, album: Album) -> bool:
    """Misma regla de visibilidad que `user_can_view_event`, aplicada a

    álbumes de la galería — nunca fotos/videos de menores públicos por
    defecto salvo que el álbum se marque `PUBLICO` explícitamente (decisión
    aprobada en FASE 0 / sección 15 del requerimiento). Un ESTUDIANTE sigue
    la misma regla distinta a PADRE que `user_can_view_event` (nunca ve
    `SOLO_PADRES`).

    Verifica `institution_id` por sí misma (mismo hardening que
    `user_can_view_student`) — ni siquiera un álbum `PUBLICO` cruza el
    límite de institución.
    """
    if album.institution_id != user.institution_id:
        return False

    if user.role.name == "ESTUDIANTE":
        if album.privacy == AlbumPrivacy.PUBLICO:
            return True
        if album.privacy == AlbumPrivacy.SOLO_PADRES:
            return False
        student = await students_repo.get_by_user_id(db, user.id)
        if student is None:
            return False
        course_ids = [c.course_id for c in album.courses]
        return await _student_enrolled_in_courses(db, student.id, course_ids)

    if user.role.name != "PADRE":
        return True

    if album.privacy == AlbumPrivacy.PUBLICO:
        return True

    guardian = await guardians_repo.get_by_user_id(db, user.id)
    if guardian is None:
        return False

    if album.privacy == AlbumPrivacy.SOLO_PADRES:
        return True

    course_ids = [c.course_id for c in album.courses]
    return await _guardian_has_child_in_courses(db, guardian.id, course_ids)


async def user_can_grade(db: AsyncSession, user: User, *, course_id: int, subject_id: int) -> bool:
    """Primitiva anti-IDOR de calificaciones (Fase 34).

    Verifica `institution_id` por sí misma primero (mismo hardening que
    `user_can_view_student`, Fase 27) — ni el curso ni la materia pueden
    ser de otra institución, sin importar el rol. Recién después: DIRECTOR
    puede calificar cualquier curso+materia de su institución; un DOCENTE
    solo dentro de sus propias asignaciones (`TeacherAssignment`) — nunca
    por tener el rol DOCENTE en general, mismo principio que
    `user_can_view_student` con PADRE: el permiso RBAC (`scores:write`)
    solo habilita la acción en general, la pertenencia real del recurso se
    verifica acá.
    """
    # `user.institution_id` es `int | None` desde la Fase 33 (nullable solo
    # para el rol global SUPERADMIN, sin institución) — DIRECTOR/DOCENTE
    # siempre lo tienen. No se importa `require_institution_id` de
    # `app.core.deps` para evitar un import circular (ese módulo ya
    # importa `role_has_permission` de este archivo).
    assert user.institution_id is not None, "Rol de institución sin institution_id."
    institution_id = user.institution_id
    subject = await grading_repo.get_subject_by_id(db, institution_id, subject_id)
    if subject is None:
        return False
    course = await grading_repo.get_course_in_institution(db, institution_id, course_id)
    if course is None:
        return False

    if user.role.name == "DIRECTOR":
        return True
    if user.role.name != "DOCENTE":
        return False

    assignment = await grading_repo.get_teacher_assignment(
        db, course_id=course_id, subject_id=subject_id, teacher_user_id=user.id
    )
    return assignment is not None
