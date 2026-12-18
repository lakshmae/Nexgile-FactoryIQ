from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user, get_password_hash
from app.dependencies.permissions import INTERNAL_ROLES, ROLE_SUPER_ADMIN, require_roles
from app.models.user import AuditLog, Role, User
from app.schemas.user import AuditLogOut, RoleOut, UserCreate, UserOut, UserUpdate
from app.services.auth_service import create_user_account, log_audit
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api", tags=["Users & Roles"])


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Role).order_by(Role.id.asc()).all()


@router.get("/users")
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    role_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(User).options(joinedload(User.role), joinedload(User.customer), joinedload(User.facility))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (User.full_name.ilike(term)) | (User.username.ilike(term)) | (User.email.ilike(term))
        )
    if role_id is not None:
        query = query.filter(User.role_id == role_id)
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    query = query.order_by(User.id.desc())
    return paginate_query(query, page, page_size, lambda u: UserOut.model_validate(u))


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    existing = (
        db.query(User)
        .filter((User.email == payload.email.lower()) | (User.username == payload.username))
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email or username already exists.")
    role = db.query(Role).filter(Role.id == payload.role_id).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found.")
    user = create_user_account(
        db=db,
        email=payload.email,
        username=payload.username,
        full_name=payload.full_name,
        password=payload.password,
        role_id=payload.role_id,
        customer_id=payload.customer_id,
        facility_id=payload.facility_id,
        phone=payload.phone,
        department=payload.department,
        is_active=payload.is_active,
    )
    log_audit(db, current_user.id, "CREATE_USER", "user", user.id, f"Created user {user.username}")
    return UserOut.model_validate(user)


@router.get("/users/{user_id}", response_model=UserOut)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.customer), joinedload(User.facility))
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return UserOut.model_validate(user)


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    update_data = payload.model_dump(exclude_unset=True)
    if "password" in update_data and update_data["password"]:
        user.hashed_password = get_password_hash(update_data.pop("password"))
    else:
        update_data.pop("password", None)

    if "email" in update_data and update_data["email"]:
        update_data["email"] = update_data["email"].lower()

    for key, val in update_data.items():
        setattr(user, key, val)

    db.commit()
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.customer), joinedload(User.facility))
        .filter(User.id == user_id)
        .first()
    )
    log_audit(db, current_user.id, "UPDATE_USER", "user", user_id, f"Updated user {user.username}")
    return UserOut.model_validate(user)


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    if user_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own account.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    user.is_active = False
    db.commit()
    log_audit(db, current_user.id, "DEACTIVATE_USER", "user", user_id, f"Deactivated user {user.username}")
    return {"message": "User deactivated successfully."}


@router.get("/audit-logs")
def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN)),
):
    query = db.query(AuditLog).order_by(AuditLog.id.desc())
    return paginate_query(query, page, page_size, lambda a: AuditLogOut.model_validate(a))
