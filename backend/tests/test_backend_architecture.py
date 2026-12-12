def test_backend_health_app_loads():
    import sys
    from pathlib import Path

    backend_directory = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(backend_directory))
    from main import app

    assert app.title == "Email Generator API"
