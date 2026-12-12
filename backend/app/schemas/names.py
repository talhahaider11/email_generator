from pydantic import BaseModel, Field, field_validator


class ManualNameRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)


class BulkNameRequest(BaseModel):
    count: int = Field(default=1, ge=1, le=1000)
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    domain: str | None = Field(default=None, max_length=255)

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, value: str | None) -> str | None:
        if value is None:
            return None
        domain = value.strip().lower().rstrip(".")
        if not domain or any(character in domain for character in "@/\\"):
            raise ValueError("Domain must be a valid DNS domain without '@'")
        labels = domain.split(".")
        if len(labels) < 2 or any(
            not label
            or len(label) > 63
            or not all(character.isalnum() or character == "-" for character in label)
            or label.startswith("-")
            or label.endswith("-")
            for label in labels
        ):
            raise ValueError("Domain must be a valid DNS domain")
        return domain


class UsernameRequest(BaseModel):
    identities: list[ManualNameRequest] = Field(min_length=1, max_length=1000)
    domain: str | None = Field(default=None, max_length=255)


class GeneratedIdentity(BaseModel):
    first_name: str
    last_name: str
    display_name: str
    username: str | None = None
    email_address: str | None = None


class BulkNameResponse(BaseModel):
    identities: list[GeneratedIdentity]
    count: int
    disclaimer: str
