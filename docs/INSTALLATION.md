# Installation Guide

## Windows development installation

1. Install Python 3.12 64-bit.
2. Open PowerShell in the project root and run the local launcher:

```powershell
.\scripts\run_local.ps1
```

The launcher creates virtual environments if needed, installs missing dependencies,
copies ignored local `.env` files from the examples, generates development secrets,
runs Alembic migrations against SQLite, prompts to create the first local administrator,
and launches the backend and desktop frontend. No Docker or local TLS certificate is
required. The default local API is `http://127.0.0.1:8000`; SQLite creates
`backend\email_generator_app.db`.

If a previous development run created SQLite tables directly without an Alembic marker,
the launcher checks those tables against the current ORM schema before recording the
baseline. A mismatched or unknown schema is left untouched and stops startup.

To start the components manually after the launcher has initialized the project:

```powershell
# Backend terminal
cd backend
.\.venv312\Scripts\python.exe ..\scripts\migrate_local_db.py
.\.venv312\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000

# Frontend terminal
cd frontend
.\.venv312\Scripts\python.exe main.py
```

Set `API_BASE_URL=http://localhost:8000` in `frontend\.env`. The current frontend is
PySide6 desktop software; `VITE_API_URL` is documented only as a future web-client
convention and is not read by this desktop application.

## PostgreSQL

SQLite is the default for local Windows development. To use a separately installed local
PostgreSQL server, set `DATABASE_URL` in `backend\.env` to:

```text
postgresql+psycopg://postgres:<password>@localhost:5432/email_generator
```

Create the `email_generator` database first, then run Alembic from the `backend` folder.
