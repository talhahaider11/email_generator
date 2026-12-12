from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.security import validate_password_policy


class CustomerCreate(BaseModel):
    customer_number: str = Field(min_length=2, max_length=50)
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=50)
    is_active: bool = True
    initial_password: str | None = Field(default=None, min_length=8, max_length=200)
    
    @field_validator("initial_password")
    @classmethod
    def validate_initial_password(cls, value: str | None) -> str | None:
        if value is not None:
            validate_password_policy(value)
        return value


class CustomerResponse(BaseModel):
    id: int
    customer_number: str
    full_name: str
    email: str
    phone: str | None
    is_active: bool
    created_at: datetime


class AccountResponse(BaseModel):
    id: int
    email_address: str
    customer_name: str | None
    customer_id: int | None
    provider: str
    provisioning_status: str
    activation_status: str
    created_at: datetime
    delivery_status: str = "pending"
    provider_login_url: str | None = None


class DashboardResponse(BaseModel):
    total_accounts: int
    successful_accounts: int
    failed_accounts: int
    pending_accounts: int
    total_customers: int
    today_activity: int
    distribution: dict[str, int] = {}


class AuditResponse(BaseModel):
    id: int
    created_at: datetime
    actor_type: str
    actor_id: int | None
    action: str
    entity_type: str
    entity_id: int | None
    details: str | None
    ip_address: str | None
