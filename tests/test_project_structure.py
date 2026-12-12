from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_required_phase_one_structure_exists():
    required_directories = [
        "frontend/app/screens",
        "frontend/app/components",
        "frontend/app/widgets",
        "frontend/app/dialogs",
        "frontend/app/navigation",
        "frontend/app/styles",
        "frontend/app/assets",
        "frontend/app/api",
        "frontend/tests",
        "backend/app/api/routes",
        "backend/app/core",
        "backend/app/database/migrations",
        "backend/app/models",
        "backend/app/schemas",
        "backend/app/services",
        "backend/app/providers",
        "backend/app/repositories",
        "backend/app/utils",
        "backend/app/workers",
        "backend/tests",
        "shared/api_contracts",
        "shared/documentation",
        "deployment",
        "scripts",
        "docs",
    ]
    missing = [path for path in required_directories if not (ROOT / path).is_dir()]
    assert not missing, f"Missing directories: {missing}"


def test_frontend_screens_exist():
    screens = [
        "login.py",
        "dashboard.py",
        "account_generator.py",
        "accounts.py",
        "customers.py",
        "reports.py",
        "settings.py",
        "activity_logs.py",
    ]
    screen_directory = ROOT / "frontend" / "app" / "screens"
    assert all((screen_directory / screen).is_file() for screen in screens)
