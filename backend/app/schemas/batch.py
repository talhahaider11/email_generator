from pydantic import BaseModel, Field


class BatchProvisionRequest(BaseModel):
    provider_id: int = Field(gt=0)
    domain: str = Field(min_length=3, max_length=255)
    count: int = Field(ge=1, le=1000)
    initial_password: str = Field(min_length=12, max_length=200)
    customer_id: int | None = Field(default=None, gt=0)
    batch_size: int = Field(default=25, ge=1, le=100)
    identities: list[dict[str, str]] | None = None


class BatchControlRequest(BaseModel):
    action: str = Field(pattern=r"^(pause|resume|cancel|retry)$")
