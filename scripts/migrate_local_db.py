"""Migrate the local database without overwriting an existing SQLite schema."""

import os
from pathlib import Path
import sys

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
os.chdir(BACKEND)
sys.path.insert(0, str(BACKEND))

from app.core.config import get_settings
from app.database.connection import engine
from app.database.base import Base


def _matches_current_metadata(connection) -> bool:
    inspector = inspect(connection)
    existing_tables = set(inspector.get_table_names())
    expected_tables = set(Base.metadata.tables)
    if not expected_tables.issubset(existing_tables):
        return False

    for table_name, table in Base.metadata.tables.items():
        actual_columns = {
            column["name"]: column
            for column in inspector.get_columns(table_name)
        }
        if set(actual_columns) != {column.name for column in table.columns}:
            return False
        for column in table.columns:
            actual = actual_columns[column.name]
            if actual["type"]._type_affinity is not column.type._type_affinity:
                return False
            if bool(actual["nullable"]) != bool(column.nullable):
                return False

        expected_primary_key = tuple(column.name for column in table.primary_key.columns)
        actual_primary_key = tuple(
            inspector.get_pk_constraint(table_name).get("constrained_columns") or ()
        )
        if actual_primary_key != expected_primary_key:
            return False

        expected_foreign_keys = {
            (
                tuple(constraint.columns.keys()),
                constraint.referred_table.name,
                tuple(element.column.name for element in constraint.elements),
            )
            for constraint in table.foreign_key_constraints
        }
        actual_foreign_keys = {
            (
                tuple(foreign_key.get("constrained_columns") or ()),
                foreign_key.get("referred_table"),
                tuple(foreign_key.get("referred_columns") or ()),
            )
            for foreign_key in inspector.get_foreign_keys(table_name)
        }
        if actual_foreign_keys != expected_foreign_keys:
            return False

        expected_unique_constraints = {
            tuple(constraint.columns.keys())
            for constraint in table.constraints
            if constraint.__class__.__name__ == "UniqueConstraint"
        }
        actual_unique_constraints = {
            tuple(constraint.get("column_names") or ())
            for constraint in inspector.get_unique_constraints(table_name)
        }
        if actual_unique_constraints != expected_unique_constraints:
            return False

        expected_indexes = {
            (tuple(index.columns.keys()), bool(index.unique))
            for index in table.indexes
        }
        actual_indexes = {
            (
                tuple(index.get("column_names") or ()),
                bool(index.get("unique")),
            )
            for index in inspector.get_indexes(table_name)
        }
        if actual_indexes != expected_indexes:
            return False
    return True


def main() -> None:
    settings = get_settings()
    alembic_config = Config(str(BACKEND / "alembic.ini"))
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    has_revision = False
    if "alembic_version" in existing_tables:
        with engine.connect() as connection:
            has_revision = (
                connection.exec_driver_sql(
                    "SELECT version_num FROM alembic_version LIMIT 1"
                ).scalar()
                is not None
            )

    application_tables = existing_tables - {"alembic_version"}
    if has_revision or not application_tables:
        command.upgrade(alembic_config, "head")
        print("Local database migrations are up to date.")
        return

    existing_tables.discard("alembic_version")
    if not settings.database_url.startswith("sqlite"):
        raise SystemExit(
            "The database has tables but no Alembic version marker. Back up the "
            "database and reconcile its migration history before continuing."
        )

    with engine.connect() as connection:
        if not _matches_current_metadata(connection):
            raise SystemExit(
                "The existing SQLite schema does not match the current application "
                "models. No data was changed; back it up and select a fresh local "
                "DATABASE_URL or reconcile the schema manually."
            )

    command.stamp(alembic_config, "head")
    print(
        "Existing SQLite schema matched the current ORM metadata; recorded the "
        "migration baseline without changing application tables."
    )


if __name__ == "__main__":
    main()
