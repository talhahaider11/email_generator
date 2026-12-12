"""Interactively create the first local super administrator, if needed."""

import getpass
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
os.chdir(BACKEND)
sys.path.insert(0, str(BACKEND))

from sqlalchemy import select

from app.core.security import hash_password, validate_password_policy
from app.database.connection import SessionLocal
from app.models.admin import Admin


def main() -> None:
    with SessionLocal() as db:
        existing_admin = db.scalar(select(Admin.id).limit(1))
        if existing_admin is not None:
            print("A local administrator already exists; no account was changed.")
            return

    print("Create the first local super administrator.")
    username = input("Admin username: ").strip().lower()
    full_name = input("Admin display name: ").strip()
    password = getpass.getpass("Admin password (hidden): ")
    confirmation = getpass.getpass("Confirm admin password: ")

    if not username or not full_name:
        raise SystemExit("Username and display name are required.")
    if password != confirmation:
        raise SystemExit("Passwords did not match; no administrator was created.")
    try:
        validate_password_policy(password)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    with SessionLocal() as db:
        if db.scalar(select(Admin.id).limit(1)) is not None:
            raise SystemExit("An administrator was created concurrently; no changes made.")
        db.add(
            Admin(
                username=username,
                full_name=full_name,
                password_hash=hash_password(password),
                role="super_admin",
                is_active=True,
            )
        )
        db.commit()
    print("Local super administrator created.")


if __name__ == "__main__":
    main()
