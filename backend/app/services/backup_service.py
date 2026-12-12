"""Database backup and restore services."""

import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from app.core.config import get_settings


def _sqlite_database_path(database_url: str) -> Path | None:
    if not database_url.startswith("sqlite"):
        return None
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        return None
    remainder = database_url[len(prefix):]
    if remainder.startswith("./"):
        remainder = remainder[2:]
    remainder = remainder.lstrip("/")
    remainder = remainder.replace("/", "\\")
    return Path(remainder)


def create_database_backup() -> tuple[Path, str]:
    settings = get_settings()
    backup_directory = Path(settings.backup_directory)
    backup_directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = backup_directory / f"email_generator_{timestamp}.db"

    source = _sqlite_database_path(settings.database_url)
    if source is None:
        raise ValueError(
            "Automatic backup is currently implemented for SQLite. "
            "Use PostgreSQL pg_dump for production databases."
        )
    if not source.exists():
        raise FileNotFoundError("The configured SQLite database does not exist")

    source_connection = sqlite3.connect(str(source))
    destination_connection = sqlite3.connect(str(destination))
    try:
        source_connection.backup(destination_connection)
    finally:
        source_connection.close()
        destination_connection.close()
    return destination, settings.database_url


def validate_sqlite_backup(file_path: Path) -> None:
    connection = sqlite3.connect(str(file_path))
    try:
        result = connection.execute("PRAGMA integrity_check").fetchone()
        if result is None or result[0] != "ok":
            raise ValueError("Backup integrity check failed")
    finally:
        connection.close()


def restore_sqlite_database(uploaded_file: bytes) -> None:
    settings = get_settings()
    source = _sqlite_database_path(settings.database_url)
    if source is None:
        raise ValueError(
            "Automatic restore is currently implemented for SQLite. "
            "Restore PostgreSQL through your database administration process."
        )
    source.parent.mkdir(parents=True, exist_ok=True)
    temporary = source.with_suffix(source.suffix + ".restore.tmp")
    temporary.write_bytes(uploaded_file)
    validate_sqlite_backup(temporary)

    backup = source.with_suffix(source.suffix + ".pre_restore.bak")
    if source.exists():
        shutil.copy2(source, backup)
    shutil.move(str(temporary), str(source))
