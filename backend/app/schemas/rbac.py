from pydantic import BaseModel

from app.db.models import Permission, Role


class PermissionPublic(BaseModel):
    code: str
    description: str | None

    @classmethod
    def from_model(cls, obj: Permission) -> "PermissionPublic":
        return cls(code=obj.code, description=obj.description)


class RolePublic(BaseModel):
    id: int
    name: str
    description: str | None
    permissions: list[PermissionPublic]

    @classmethod
    def from_model(cls, obj: Role) -> "RolePublic":
        return cls(
            id=obj.id,
            name=obj.name,
            description=obj.description,
            permissions=[PermissionPublic.from_model(p) for p in obj.permissions],
        )


class RolePermissionsUpdate(BaseModel):
    permission_codes: list[str]
