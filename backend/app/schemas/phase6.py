from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.security import validate_password_policy


class CustomerLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)


class CustomerPasswordResetRequest(BaseModel):
    email: EmailStr


class CustomerPasswordResetConfirm(BaseModel):
    token: str = Field(min_length=32, max_length=200)
    new_password: str = Field(min_length=12, max_length=200)
    
    @field_validator("new_password")
    @classmethod
    def validate_reset_password(cls, value: str) -> str:
        validate_password_policy(value)
        return value


class AccountAssignmentCreate(BaseModel):
    customer_id: int = Field(gt=0)
    account_id: int = Field(gt=0)


class CredentialDeliveryCreate(BaseModel):
    customer_id: int = Field(gt=0)
    account_id: int = Field(gt=0)
    delivery_method: str = Field(pattern=r"^(secure_link|encrypted_email|download)$")
    initial_password: str | None = Field(default=None, min_length=8, max_length=200)


class DeliveryResponse(BaseModel):
    id: int
    customer_id: int
    account_id: int
    delivery_method: str
    status: str
    instructions: str | None
    delivered_at: datetime | None


class SupportTicketCreate(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    message: str = Field(min_length=3, max_length=5000)


class SupportTicketResponse(BaseModel):
    id: int
    customer_id: int
    subject: str
    message: str
    status: str
    created_at: datetime
