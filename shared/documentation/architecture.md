# Phase 1 Architecture

The frontend is an independent PySide6 application.
The backend is an independent FastAPI application.

- Frontend API calls use `API_BASE_URL`.
- Frontend does not contain database or provider code.
- Backend owns SQLAlchemy, migrations, authentication, provisioning and audit data.
- PostgreSQL is the target production database.
