from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Enrollment,
    Permission,
    Report,
    RolePermission,
    Student,
    StudentGuardian,
    TuitionCharge,
    User,
)
from app.repositories import guardians as guardians_repo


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
    """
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

    siempre a través del estudiante dueño de la matrícula.
    """
    student = await db.get(Student, enrollment.student_id)
    if student is None:
        return False
    return await user_can_view_student(db, user, student)


async def user_can_view_charge(db: AsyncSession, user: User, charge: TuitionCharge) -> bool:
    """Misma primitiva anti-IDOR aplicada a una mensualidad: se resuelve

    siempre a través del estudiante dueño de la mensualidad.
    """
    student = await db.get(Student, charge.student_id)
    if student is None:
        return False
    return await user_can_view_student(db, user, student)


async def user_can_view_report(db: AsyncSession, user: User, report: Report) -> bool:
    """Misma primitiva anti-IDOR aplicada a un boletín: se resuelve siempre

    a través del estudiante dueño del boletín.
    """
    student = await db.get(Student, report.student_id)
    if student is None:
        return False
    return await user_can_view_student(db, user, student)
