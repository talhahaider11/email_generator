# Email Generator

The application is split into independent desktop frontend and FastAPI backend modules.
Database access and provider integrations exist only in the backend.

## Run backend

```powershell
.\scripts\run_local.ps1
```

This starts the local SQLite-backed API and PySide6 desktop UI without Docker. See
[docs/LOCALHOST.md](./docs/LOCALHOST.md) for provider credentials, setup, and the first
authorized account provisioning walkthrough.

## Phase 3 name generation

Phase 3 provides authenticated REST endpoints for synthetic American-style identities:

- `GET /api/v1/names/random`
- `POST /api/v1/names/validate`
- `POST /api/v1/names/generate`
- `POST /api/v1/names/usernames`

Bulk generation supports 1–1000 identities, manual first/last names, unique display-name
suffixes, unique usernames, optional authorized domains, and occupied-name collision checks.
Generated identities are synthetic samples and must not be used to misrepresent a person
or bypass email provider verification.

## Phase 4 desktop UI

The PySide6 frontend is independent from the backend database and provider modules.
It includes:

- Dark and light professional themes
- Responsive sidebar navigation
- Administrator login
- Dashboard with provisioning metrics
- American name generation workspace
- Batch provisioning screen
- Searchable account and customer tables
- Reports with CSV export
- Activity log view
- Persisted frontend settings
- REST API timeout and connection error handling

Run the frontend:

```powershell
cd frontend
python main.py
```

API documentation: `http://localhost:8000/docs`

## Run frontend

```powershell
cd frontend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Set `API_BASE_URL` in `frontend/.env` or the frontend environment.

## Phase 2 backend

The backend includes PostgreSQL-ready SQLAlchemy models, SQLite development fallback,
Argon2 password hashing, JWT access tokens, role permissions, CORS configuration,
and Alembic migration support.

Run migrations:

```powershell
cd backend
alembic upgrade head
```

Start the API:

```powershell
uvicorn main:app --reload
```

## Phase 5 frontend-backend integration

The frontend communicates only with the FastAPI REST API. Phase 5 adds live endpoints
and UI binding for:

- Dashboard metrics and audit activity
- Account search, filtering, refresh and activation deactivation
- Customer listing and registration
- Audit log search and refresh
- Server-backed reports and CSV export
- 401/403/404/408/422/500-classified API error handling

Key endpoints:

- `GET /api/v1/dashboard`
- `GET /api/v1/accounts`
- `POST /api/v1/accounts/{account_id}/deactivate`
- `GET /api/v1/customers`
- `POST /api/v1/customers`
- `GET /api/v1/audit`

## Phase 7 reporting and exports

Phase 7 provides administrator-only server-generated reports:

- CSV and Excel (.xlsx) exports
- All, successful, failed and date-wise report filters
- Optional customer ID filtering
- Optional inclusive date range
- No initial passwords or encrypted credentials included
- `Cache-Control: no-store` and attachment headers
- Export activity is added to audit logs

Endpoint:

- `GET /api/v1/reports/export`

## Phase 8 security and testing

Phase 8 hardens the application with:

- Argon2 password hashing and strong-password validation
- JWT role separation for admins and customers
- In-memory API rate limiting and login attempt limiting
- Security headers including CSP-compatible frame/content protections
- Super-admin-only database backup and restore
- SQLite integrity validation before restore
- Pre-restore database copy
- Audit records for database operations
- Credential encryption separated from JWT secrets
- Independent backend and frontend test suites
- Production PostgreSQL backup guidance with `pg_dump`

## Phase 6 customer management and secure delivery

Phase 6 adds:

- Independent customer JWT login
- Customer-only assigned-account listing
- Secure password reset request and confirmation
- Account assignment and ownership tracking
- Encrypted initial credential storage
- Password change and recovery instructions
- Customer support ticket history
- Admin assignment, delivery and support controls

Customer portal endpoints:

- `POST /api/v1/customers/portal/login`
- `GET /api/v1/customers/portal/me`
- `GET /api/v1/customers/portal/accounts`
- `POST /api/v1/customers/portal/reset-request`
- `POST /api/v1/customers/portal/reset-confirm`
- `POST /api/v1/customers/assignments`
- `POST /api/v1/customers/deliveries`
- `POST /api/v1/customers/portal/support`
- `GET /api/v1/customers/portal/support`

## Phase 9 integration, deployment and packaging

Phase 9 provides:

- Independent backend and frontend test runners
- Full backend/frontend test suite command
- Dockerized PostgreSQL and FastAPI backend
- Docker health checks
- Windows PyInstaller specifications
- Backend standalone executable
- Frontend Windows desktop executable
- Clean installation and provider setup guides
- Deployment and troubleshooting documentation

## Render.com deployment

The root `render.yaml` deploys the FastAPI backend and a managed PostgreSQL database
from the repository root. See [docs/DEPLOYMENT.md](./docs/DEPLOYMENT.md) for dashboard
settings and environment configuration.

The current PySide6 frontend is a Windows desktop application, not a web frontend, so it
does not deploy as a Render Static Site or Web Service. Run it on the user's computer and
set `API_BASE_URL` to the deployed Render API URL.

Run all tests:

```powershell
.\scripts\run_all_tests.ps1
```

Build Windows executables:

```powershell
.\scripts\build_backend.ps1
.\scripts\build_frontend.ps1
```

Start Docker deployment:

```powershell
.\scripts\run_docker.ps1
```

## Additional Provider Integration Phase

The backend now includes:

- A provider abstraction interface
- Google Workspace Admin SDK / Directory API client
- Microsoft 365 Microsoft Graph client
- Authorized provider configuration endpoints
- Provider availability checks
- Duplicate and quota error mapping
- Provider-confirmed external account IDs
- Secret-reference-only provider configuration
- Frontend provider selection and confirmed provisioning action

Provider endpoints:

- `GET /api/v1/providers`
- `POST /api/v1/providers`
- `PUT /api/v1/providers/{provider_id}`
- `POST /api/v1/providers/{provider_id}/availability`
- `POST /api/v1/providers/provision`

Real provider use requires approved Google Workspace or Microsoft 365 administrative
credentials configured outside source code. The application never reports success unless
the provider returns a confirmed external account identifier.

## Additional Production Provisioning Phase

Implemented:

- Batch provisioning jobs with database-backed status
- Background worker execution
- Pause, resume, cancel and retry controls
- Provider-confirmed account creation only
- Batch progress counters
- Duplicate account and failure logs
- Encrypted common initial-password settings
- Batch initial-password encryption
- One-time secure credential delivery links
- Delivery status on account records
- Dashboard account distribution
- Backend settings endpoints
- Account table delivery status

## Additional Production Release / Verification Phase

Implemented:

- Production secret and PostgreSQL configuration validation
- Administrator CRUD and role management
- Administrator session revocation on logout, password or activation changes
- PostgreSQL backup and restore PowerShell scripts
- Windows executable artifact verification script
- Docker Compose PostgreSQL health dependencies
- GitHub Actions backend/frontend CI workflow
- Complete Alembic migration chain through `0004_phase3`

Before a live provider deployment:

- Run the application only with approved Google Workspace or Microsoft 365 credentials.
- Replace every development placeholder secret.
- Run migrations against PostgreSQL.
- Execute Docker Compose on a host with Docker installed.
- Verify both PyInstaller executables on a clean Windows 11 host.
- Run provider sandbox provisioning before production use.
