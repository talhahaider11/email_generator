from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.audit import AuditLog
from app.models.customer import Customer
from app.schemas.integration import CustomerCreate, CustomerResponse
from app.core.security import hash_password

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=list[CustomerResponse])
def list_customers(
    search: str | None = Query(default=None, max_length=200),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> list[CustomerResponse]:
    del admin
    statement = select(Customer)
    if search:
        pattern = f"%{search.strip().lower()}%"
        statement = statement.where(
            Customer.full_name.ilike(pattern)
            | Customer.email.ilike(pattern)
            | Customer.customer_number.ilike(pattern)
        )
    customers = db.scalars(statement.order_by(Customer.created_at.desc())).all()
    return [
        CustomerResponse(
            id=customer.id,
            customer_number=customer.customer_number,
            full_name=customer.full_name,
            email=customer.email,
            phone=customer.phone,
            is_active=customer.is_active,
            created_at=customer.created_at,
        )
        for customer in customers
    ]


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> CustomerResponse:
    customer = Customer(
        customer_number=payload.customer_number.strip(),
        full_name=payload.full_name.strip(),
        email=str(payload.email).strip().lower(),
        phone=payload.phone.strip() if payload.phone else None,
        is_active=payload.is_active,
        password_hash=(
            hash_password(payload.initial_password)
            if payload.initial_password
            else None
        ),
    )
    db.add(customer)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Customer number or email already exists",
        ) from exc
    db.refresh(customer)
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="customer.create",
            entity_type="customer",
            entity_id=customer.id,
            details="Customer registered",
        )
    )
    db.commit()
    return CustomerResponse(
        id=customer.id,
        customer_number=customer.customer_number,
        full_name=customer.full_name,
        email=customer.email,
        phone=customer.phone,
        is_active=customer.is_active,
        created_at=customer.created_at,
    )
