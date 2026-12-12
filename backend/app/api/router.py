"""Central API route registration."""

from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.names import router as names_router
from app.api.routes.accounts import router as accounts_router
from app.api.routes.customers import router as customers_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.audit import router as audit_router
from app.api.routes.customer_portal import router as customer_portal_router
from app.api.routes.reports import router as reports_router
from app.api.routes.security import router as security_router
from app.api.routes.providers import router as providers_router
from app.api.routes.batch import router as batch_router
from app.api.routes.settings import router as settings_router
from app.api.routes.delivery import router as delivery_router
from app.api.routes.admins import router as admins_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(names_router)
api_router.include_router(accounts_router)
api_router.include_router(customers_router)
api_router.include_router(dashboard_router)
api_router.include_router(audit_router)
api_router.include_router(customer_portal_router)
api_router.include_router(reports_router)
api_router.include_router(security_router)
api_router.include_router(providers_router)
api_router.include_router(batch_router)
api_router.include_router(settings_router)
api_router.include_router(delivery_router)
api_router.include_router(admins_router)
