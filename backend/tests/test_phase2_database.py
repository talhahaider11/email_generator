from sqlalchemy import inspect

from app.database.base import Base
from app.database.connection import engine
from app.models import (  # noqa: F401
    AccountAssignment,
    Admin,
    AuditLog,
    Customer,
    EmailAccount,
    EmailProvider,
    ProvisioningJob,
    ProvisioningLog,
)


def test_database_metadata_contains_phase_two_models():
    Base.metadata.create_all(engine)
    table_names = set(inspect(engine).get_table_names())
    expected = {
        "admins",
        "customers",
        "email_providers",
        "email_accounts",
        "provisioning_jobs",
        "provisioning_logs",
        "account_assignments",
        "audit_logs",
    }
    assert expected.issubset(table_names)
