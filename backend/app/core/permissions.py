"""Role-based authorization definitions."""

from enum import StrEnum


class Role(StrEnum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    CUSTOMER = "customer"
    SUPPORT = "support"


ROLE_PERMISSIONS: dict[Role, frozenset[str]] = {
    Role.SUPER_ADMIN: frozenset({"*"}),
    Role.ADMIN: frozenset(
        {
            "customers:read",
            "customers:write",
            "accounts:read",
            "accounts:write",
            "provisioning:read",
            "provisioning:write",
            "reports:read",
            "reports:export",
            "settings:read",
            "audit:read",
        }
    ),
    Role.CUSTOMER: frozenset({"own_accounts:read", "own_profile:read"}),
    Role.SUPPORT: frozenset(
        {
            "customers:read",
            "accounts:read",
            "provisioning:read",
            "reports:read",
        }
    ),
}


def has_permission(role: str, permission: str) -> bool:
    try:
        role_value = Role(role)
    except ValueError:
        return False
    permissions = ROLE_PERMISSIONS[role_value]
    return "*" in permissions or permission in permissions
