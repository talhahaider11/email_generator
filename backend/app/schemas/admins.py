from pydantic import BaseModel, Field


class AdminCreate(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=200)
    role: str = Field(pattern=r"^(super_admin|admin|support)$")
    is_active: bool = True


class AdminUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    password: str | None = Field(default=None, min_length=12, max_length=200)
    role: str | None = Field(default=None, pattern=r"^(super_admin|admin|support)$")
    is_active: bool | None = None


class AdminResponse(BaseModel):
    id: int
    username: str
    full_name: str
    role: str
    is_active: bool
