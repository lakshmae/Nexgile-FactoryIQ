from typing import Callable
from fastapi import Depends, HTTPException, status

from app.dependencies.auth import get_current_user
from app.models.user import User

ROLE_SUPER_ADMIN = "Super Admin"
ROLE_CUSTOMER = "Customer"
ROLE_ENGINEERING_MANAGER = "Engineering Manager"
ROLE_PROJECT_MANAGER = "Project Manager"
ROLE_PRODUCTION_MANAGER = "Production Manager"
ROLE_PRODUCTION_OPERATOR = "Production Operator"
ROLE_QUALITY_MANAGER = "Quality Manager"
ROLE_QUALITY_ENGINEER = "Quality Engineer"
ROLE_SUPPLY_CHAIN_MANAGER = "Supply Chain Manager"
ROLE_LOGISTICS_MANAGER = "Logistics Manager"
ROLE_SERVICE_MANAGER = "Service Manager"
ROLE_SERVICE_ENGINEER = "Service Engineer"

ALL_ROLES = [
    ROLE_SUPER_ADMIN,
    ROLE_CUSTOMER,
    ROLE_ENGINEERING_MANAGER,
    ROLE_PROJECT_MANAGER,
    ROLE_PRODUCTION_MANAGER,
    ROLE_PRODUCTION_OPERATOR,
    ROLE_QUALITY_MANAGER,
    ROLE_QUALITY_ENGINEER,
    ROLE_SUPPLY_CHAIN_MANAGER,
    ROLE_LOGISTICS_MANAGER,
    ROLE_SERVICE_MANAGER,
    ROLE_SERVICE_ENGINEER,
]

INTERNAL_ROLES = [r for r in ALL_ROLES if r != ROLE_CUSTOMER]

MODULE_PERMISSIONS = {
    "dashboard": ALL_ROLES,
    "projects_read": ALL_ROLES,
    "projects_write": [ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER, ROLE_ENGINEERING_MANAGER],
    "milestones_write": [ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER, ROLE_ENGINEERING_MANAGER],
    "work_orders_read": ALL_ROLES,
    "work_orders_write": [ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER, ROLE_PRODUCTION_MANAGER, ROLE_ENGINEERING_MANAGER],
    "production_read": ALL_ROLES,
    "production_write": [ROLE_SUPER_ADMIN, ROLE_PRODUCTION_MANAGER, ROLE_PRODUCTION_OPERATOR],
    "quality_read": INTERNAL_ROLES,
    "quality_write": [
        ROLE_SUPER_ADMIN,
        ROLE_QUALITY_MANAGER,
        ROLE_QUALITY_ENGINEER,
        ROLE_PRODUCTION_MANAGER,
        ROLE_PRODUCTION_OPERATOR,
    ],
    "quality_compliance_write": [ROLE_SUPER_ADMIN, ROLE_QUALITY_MANAGER, ROLE_QUALITY_ENGINEER],
    "supply_chain_read": [
        ROLE_SUPER_ADMIN,
        ROLE_SUPPLY_CHAIN_MANAGER,
        ROLE_PROJECT_MANAGER,
        ROLE_PRODUCTION_MANAGER,
        ROLE_LOGISTICS_MANAGER,
        ROLE_SERVICE_MANAGER,
    ],
    "supply_chain_write": [ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER],
    "inventory_write": [ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER, ROLE_PRODUCTION_MANAGER],
    "logistics_read": ALL_ROLES,
    "logistics_write": [ROLE_SUPER_ADMIN, ROLE_LOGISTICS_MANAGER, ROLE_SUPPLY_CHAIN_MANAGER],
    "after_sales_read": [ROLE_SUPER_ADMIN, ROLE_CUSTOMER, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER, ROLE_LOGISTICS_MANAGER, ROLE_QUALITY_MANAGER],
    "rma_submit": [ROLE_SUPER_ADMIN, ROLE_CUSTOMER, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER],
    "service_manage": [ROLE_SUPER_ADMIN, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER],
    "documents_read": ALL_ROLES,
    "documents_upload": INTERNAL_ROLES,
    "documents_approve": [ROLE_SUPER_ADMIN, ROLE_ENGINEERING_MANAGER, ROLE_PROJECT_MANAGER, ROLE_QUALITY_MANAGER],
    "knowledge_write": INTERNAL_ROLES,
    "analytics_read": INTERNAL_ROLES,
    "users_manage": [ROLE_SUPER_ADMIN],
}


def require_roles(*allowed_roles: str) -> Callable:
    def _role_checker(current_user: User = Depends(get_current_user)) -> User:
        role_name = current_user.role.name if current_user.role else ""
        if role_name == ROLE_SUPER_ADMIN or role_name in allowed_roles:
            return current_user
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{role_name}' is not authorized to perform this action.",
        )

    return _role_checker


def is_customer_user(user: User) -> bool:
    return bool(user.role and user.role.name == ROLE_CUSTOMER)


def ensure_customer_access(resource_customer_id: int | None, current_user: User) -> None:
    if is_customer_user(current_user):
        if current_user.customer_id is None or resource_customer_id != current_user.customer_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: resource belongs to another customer organization.",
            )
