from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.customer import Customer
from app.models.email_account import EmailAccount
from app.schemas.names import (
    BulkNameRequest,
    BulkNameResponse,
    GeneratedIdentity,
    ManualNameRequest,
    UsernameRequest,
)
from app.services.name_generator import (
    NameGenerator,
    make_username,
    normalize_name,
)

router = APIRouter(prefix="/names", tags=["american names"])


def _existing_identity_keys(db: Session) -> set[str]:
    identities = set(db.scalars(select(EmailAccount.display_name)))
    identities.update(db.scalars(select(Customer.full_name)))
    return identities


def _existing_usernames(db: Session) -> set[str]:
    addresses = db.scalars(select(EmailAccount.email_address))
    return {address.split("@", 1)[0].casefold() for address in addresses}


@router.get("/random", response_model=GeneratedIdentity)
def random_name(admin: Admin = Depends(get_current_admin)) -> GeneratedIdentity:
    del admin
    identity = NameGenerator().generate()
    return GeneratedIdentity(**identity)


@router.post("/validate", response_model=GeneratedIdentity)
def validate_manual_name(
    payload: ManualNameRequest,
    admin: Admin = Depends(get_current_admin),
) -> GeneratedIdentity:
    del admin
    try:
        first_name = normalize_name(payload.first_name)
        last_name = normalize_name(payload.last_name)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    return GeneratedIdentity(
        first_name=first_name,
        last_name=last_name,
        display_name=f"{first_name} {last_name}",
        username=make_username(first_name, last_name),
    )


@router.post("/generate", response_model=BulkNameResponse)
def generate_names(
    payload: BulkNameRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> BulkNameResponse:
    del admin
    generator = NameGenerator()
    try:
        identities = generator.generate_unique_bulk(
            count=payload.count,
            first_name=payload.first_name,
            last_name=payload.last_name,
            occupied=_existing_identity_keys(db),
        )
        usernames = generator.generate_usernames(
            identities,
            occupied=_existing_usernames(db),
        )
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    results = []
    for identity, username in zip(identities, usernames, strict=True):
        results.append(
            GeneratedIdentity(
                **identity,
                username=username,
                email_address=f"{username}@{payload.domain}" if payload.domain else None,
            )
        )

    return BulkNameResponse(
        identities=results,
        count=len(results),
        disclaimer=(
            "Generated identities are synthetic samples for authorized workflows "
            "and must not be used to misrepresent a person or bypass provider verification."
        ),
    )


@router.post("/usernames")
def generate_usernames(
    payload: UsernameRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    del admin
    try:
        identities = []
        for identity in payload.identities:
            first_name = normalize_name(identity.first_name)
            last_name = normalize_name(identity.last_name)
            identities.append(
                {
                    "first_name": first_name,
                    "last_name": last_name,
                    "display_name": f"{first_name} {last_name}",
                }
            )
        usernames = NameGenerator().generate_usernames(
            identities,
            occupied=_existing_usernames(db),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return {
        "usernames": [
            {
                "username": username,
                "email_address": (
                    f"{username}@{payload.domain}" if payload.domain else None
                ),
            }
            for username in usernames
        ]
    }
