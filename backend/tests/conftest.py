import os
from pathlib import Path


test_database = (Path(__file__).resolve().parent / "test_suite.db").as_posix()
os.environ["DATABASE_URL"] = f"sqlite:///{test_database}"
os.environ["APP_ENVIRONMENT"] = "testing"
