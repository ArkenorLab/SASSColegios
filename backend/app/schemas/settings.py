from pydantic import BaseModel, Field


class MoraPolicyPublic(BaseModel):
    grace_days: int
    # Fijos, nunca editables desde acá — ver el comentario en
    # `app.services.settings.MORA_POLICY_KEY`.
    auto_block: bool
    blocked_actions: list[str]


class MoraPolicyUpdate(BaseModel):
    grace_days: int = Field(ge=0, le=365)
