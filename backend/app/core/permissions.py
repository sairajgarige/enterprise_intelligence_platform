"""Role-Based Access Control (RBAC) roles and granular permission matrix."""

from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    """Enterprise roles ordered from highest to lowest privilege."""

    SUPER_ADMIN = "super_admin"
    ORG_ADMIN = "org_admin"
    BUSINESS_MANAGER = "business_manager"
    HR_MANAGER = "hr_manager"
    DATA_ANALYST = "data_analyst"
    SUPPORT_MANAGER = "support_manager"
    IT_OPS_MANAGER = "it_ops_manager"
    EMPLOYEE = "employee"


ROLE_LABELS: dict[Role, str] = {
    Role.SUPER_ADMIN: "Super Administrator",
    Role.ORG_ADMIN: "Organization Administrator",
    Role.BUSINESS_MANAGER: "Business Manager",
    Role.HR_MANAGER: "HR Manager",
    Role.DATA_ANALYST: "Data Analyst",
    Role.SUPPORT_MANAGER: "Customer Support Manager",
    Role.IT_OPS_MANAGER: "IT Operations Manager",
    Role.EMPLOYEE: "Employee",
}

VALID_ROLE_VALUES: tuple[str, ...] = tuple(role.value for role in Role)


class Permission(str, Enum):
    """Granular domain permissions validated exclusively on the backend."""

    # Organization management
    ORG_CREATE = "org:create"
    ORG_LIST_ALL = "org:list_all"
    ORG_READ = "org:read"
    ORG_UPDATE = "org:update"

    # User & invitation management
    USERS_READ = "users:read"
    USERS_INVITE = "users:invite"
    USERS_UPDATE = "users:update"
    USERS_ASSIGN_ROLE = "users:assign_role"

    # Audit & compliance
    AUDIT_READ = "audit:read"
    AUDIT_READ_ALL = "audit:read_all"

    # Future AI/ML workspace permissions
    DOCUMENTS_READ = "documents:read"
    DOCUMENTS_WRITE = "documents:write"
    CONVERSATIONS_READ = "conversations:read"
    CONVERSATIONS_WRITE = "conversations:write"
    MODELS_READ = "models:read"
    MODELS_MANAGE = "models:manage"
    PREDICTIONS_READ = "predictions:read"
    PREDICTIONS_CREATE = "predictions:create"
    WORKFLOWS_READ = "workflows:read"
    WORKFLOWS_EXECUTE = "workflows:execute"
    ANALYTICS_READ = "analytics:read"


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.SUPER_ADMIN: frozenset(Permission),
    Role.ORG_ADMIN: frozenset(
        {
            Permission.ORG_READ,
            Permission.ORG_UPDATE,
            Permission.USERS_READ,
            Permission.USERS_INVITE,
            Permission.USERS_UPDATE,
            Permission.USERS_ASSIGN_ROLE,
            Permission.AUDIT_READ,
            Permission.DOCUMENTS_READ,
            Permission.DOCUMENTS_WRITE,
            Permission.CONVERSATIONS_READ,
            Permission.CONVERSATIONS_WRITE,
            Permission.MODELS_READ,
            Permission.MODELS_MANAGE,
            Permission.PREDICTIONS_READ,
            Permission.PREDICTIONS_CREATE,
            Permission.WORKFLOWS_READ,
            Permission.WORKFLOWS_EXECUTE,
            Permission.ANALYTICS_READ,
        }
    ),
    Role.BUSINESS_MANAGER: frozenset(
        {
            Permission.ORG_READ,
            Permission.USERS_READ,
            Permission.AUDIT_READ,
            Permission.DOCUMENTS_READ,
            Permission.CONVERSATIONS_READ,
            Permission.CONVERSATIONS_WRITE,
            Permission.MODELS_READ,
            Permission.PREDICTIONS_READ,
            Permission.PREDICTIONS_CREATE,
            Permission.WORKFLOWS_READ,
            Permission.WORKFLOWS_EXECUTE,
            Permission.ANALYTICS_READ,
        }
    ),
    Role.DATA_ANALYST: frozenset(
        {
            Permission.ORG_READ,
            Permission.DOCUMENTS_READ,
            Permission.DOCUMENTS_WRITE,
            Permission.CONVERSATIONS_READ,
            Permission.CONVERSATIONS_WRITE,
            Permission.MODELS_READ,
            Permission.MODELS_MANAGE,
            Permission.PREDICTIONS_READ,
            Permission.PREDICTIONS_CREATE,
            Permission.WORKFLOWS_READ,
            Permission.WORKFLOWS_EXECUTE,
            Permission.ANALYTICS_READ,
        }
    ),
    Role.SUPPORT_MANAGER: frozenset(
        {
            Permission.ORG_READ,
            Permission.USERS_READ,
            Permission.DOCUMENTS_READ,
            Permission.CONVERSATIONS_READ,
            Permission.CONVERSATIONS_WRITE,
            Permission.PREDICTIONS_READ,
            Permission.WORKFLOWS_READ,
            Permission.ANALYTICS_READ,
        }
    ),
    Role.HR_MANAGER: frozenset(
        {
            Permission.ORG_READ,
            Permission.USERS_READ,
            Permission.DOCUMENTS_READ,
            Permission.DOCUMENTS_WRITE,
            Permission.CONVERSATIONS_READ,
            Permission.CONVERSATIONS_WRITE,
            Permission.WORKFLOWS_READ,
            Permission.ANALYTICS_READ,
        }
    ),
    Role.IT_OPS_MANAGER: frozenset(
        {
            Permission.ORG_READ,
            Permission.DOCUMENTS_READ,
            Permission.DOCUMENTS_WRITE,
            Permission.CONVERSATIONS_READ,
            Permission.CONVERSATIONS_WRITE,
            Permission.MODELS_READ,
            Permission.PREDICTIONS_READ,
            Permission.WORKFLOWS_READ,
            Permission.WORKFLOWS_EXECUTE,
            Permission.ANALYTICS_READ,
        }
    ),
    Role.EMPLOYEE: frozenset(
        {
            Permission.ORG_READ,
            Permission.DOCUMENTS_READ,
            Permission.CONVERSATIONS_READ,
            Permission.CONVERSATIONS_WRITE,
            Permission.PREDICTIONS_READ,
            Permission.ANALYTICS_READ,
        }
    ),
}


def get_permissions_for_role(role: str | Role) -> frozenset[Permission]:
    """Return immutable permission set for a given role name or enum."""
    try:
        resolved = role if isinstance(role, Role) else Role(role)
    except ValueError:
        return frozenset()
    return ROLE_PERMISSIONS.get(resolved, frozenset())


def has_permission(role: str | Role, permission: Permission) -> bool:
    """Return True if the specified role grants the requested permission."""
    return permission in get_permissions_for_role(role)
