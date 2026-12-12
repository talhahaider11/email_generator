# Native Render and Windows Deployment

## Render.com API deployment

The repository includes a root-level `render.yaml` Blueprint for the FastAPI backend
and a managed PostgreSQL database. Render uses its native Python runtime and installs
dependencies from `backend/requirements.txt`.

The current frontend is a PySide6 Windows desktop application, not a browser application.
It cannot run as a Render Static Site or as a headless Render web service. Deploy only
the API to Render and configure the installed desktop application with:

```text
API_BASE_URL=https://<your-render-backend-host>
```

In the Render dashboard, create the API as a Python Web Service with:

| Setting | Value |
| --- | --- |
| Root Directory | `.` |
| Build Command | `pip install -r backend/requirements.txt` |
| Start Command | `cd backend && alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port $PORT --proxy-headers` |
| Health Check Path | `/health` |

Set `APP_ENVIRONMENT=production`, `DEBUG=false`, and configure PostgreSQL, a unique
`JWT_SECRET_KEY`, and a unique `CREDENTIAL_ENCRYPTION_KEY` of at least 32 characters.
The Blueprint generates the two application secrets and links `DATABASE_URL` to its
managed PostgreSQL database. Its `CORS_ORIGINS` is empty because the current native
desktop client is not subject to browser CORS; set explicit trusted origins if a browser
client is added later. Add provider credentials as Render secrets only when an approved
provider has been configured.

Render's filesystem is ephemeral by default. The `./backups` directory is not a
persistent backup target; configure a separate persistent storage or external backup
destination before relying on application-generated backups.

## Frontend deployment target

The `frontend` directory is a PySide6 native desktop client, not a Node.js or browser
frontend. It has no `package.json`, Vite build, or static web bundle and cannot be
deployed as a Render Static Site or web service. Build it for Windows using the
PyInstaller script below and configure its API URL to the deployed Render backend.
The backend is the only web service in the Render Blueprint.

## Windows desktop executable

Run:

```powershell
.\scripts\build_frontend.ps1
.\scripts\build_backend.ps1
```

Output directories:

- `frontend\dist\EmailGenerator`
- `backend\dist\EmailGeneratorBackend`

The desktop executable communicates only with the independently configured backend URL.
