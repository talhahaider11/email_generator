from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_release_artifacts_exist():
    required = [
        ROOT / "app" / "database" / "migrations" / "versions" / "0004_phase3_admin_sessions.py",
        ROOT / "app" / "api" / "routes" / "admins.py",
        ROOT.parent / "scripts" / "backup_postgresql.ps1",
        ROOT.parent / "scripts" / "restore_postgresql.ps1",
        ROOT.parent / "scripts" / "check_windows_build.ps1",
        ROOT.parent / ".github" / "workflows" / "ci.yml",
    ]
    assert all(path.is_file() for path in required)
