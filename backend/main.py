"""FastAPI backend entry point."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

from app.api.router import api_router
from app.core.config import get_settings
from app.database.connection import create_database_tables
from app.core.middleware import SecurityHeadersMiddleware
from app.models import (  # noqa: F401 - register SQLAlchemy models
    AccountAssignment,
    Admin,
    AuditLog,
    Customer,
    EmailAccount,
    EmailProvider,
    ProvisioningJob,
    ProvisioningLog,
    CredentialDelivery,
    SupportTicket,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(application: FastAPI):
    settings.validate_release_configuration()
    Path(settings.backup_directory).mkdir(parents=True, exist_ok=True)
    create_database_tables()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityHeadersMiddleware)
app.include_router(api_router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "phase": "release-verification"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        proxy_headers=True,
    )
