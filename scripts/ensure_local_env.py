"""Create ignored local env files and generate development-only application secrets."""

from pathlib import Path
import secrets
import shutil

from cryptography.fernet import Fernet


ROOT = Path(__file__).resolve().parents[1]


def _read_assignments(lines: list[str]) -> dict[str, str]:
    assignments = {}
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        assignments[key.strip()] = value.strip().strip("\"'")
    return assignments


def _ensure_file(target: Path, example: Path) -> None:
    if not target.exists():
        shutil.copyfile(example, target)


def ensure_local_environment() -> None:
    backend_env = ROOT / "backend" / ".env"
    backend_example = ROOT / "backend" / ".env.example"
    frontend_env = ROOT / "frontend" / ".env"
    frontend_example = ROOT / "frontend" / ".env.example"
    _ensure_file(backend_env, backend_example)
    _ensure_file(frontend_env, frontend_example)

    lines = backend_env.read_text(encoding="utf-8").splitlines()
    values = _read_assignments(lines)
    if values.get("APP_ENVIRONMENT", "development").lower() != "development":
        raise RuntimeError(
            "Development secrets are generated only when APP_ENVIRONMENT=development"
        )
    updates = {}

    jwt_secret = values.get("JWT_SECRET_KEY") or values.get("SECRET_KEY")
    if not jwt_secret or jwt_secret.lower().startswith("replace-with"):
        updates["JWT_SECRET_KEY"] = secrets.token_urlsafe(48)
    elif not values.get("JWT_SECRET_KEY"):
        updates["JWT_SECRET_KEY"] = jwt_secret

    encryption_key = (
        values.get("CREDENTIAL_ENCRYPTION_KEY") or values.get("ENCRYPTION_KEY")
    )
    if not encryption_key or encryption_key.lower().startswith("replace-with"):
        updates["CREDENTIAL_ENCRYPTION_KEY"] = Fernet.generate_key().decode("ascii")
    elif not values.get("CREDENTIAL_ENCRYPTION_KEY"):
        updates["CREDENTIAL_ENCRYPTION_KEY"] = encryption_key

    if updates:
        output = []
        written = set()
        for line in lines:
            key = line.split("=", 1)[0].strip() if "=" in line else ""
            if key in updates:
                output.append(f"{key}={updates[key]}")
                written.add(key)
            else:
                output.append(line)
        for key, value in updates.items():
            if key not in written:
                output.append(f"{key}={value}")
        backend_env.write_text("\n".join(output) + "\n", encoding="utf-8")

    print(f"Local environment files are ready: {backend_env} and {frontend_env}")
    if updates:
        print("Generated missing development secrets; values were not printed.")


if __name__ == "__main__":
    ensure_local_environment()
