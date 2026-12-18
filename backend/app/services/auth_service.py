from datetime import datetime, timezone
from sqlalchemy.orm import Session, joinedload

from app.dependencies.auth import get_password_hash, verify_password
from app.models.user import AuditLog, Role, User


def authenticate_user(db: Session, username_or_email: str, password: str) -> User | None:
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.customer), joinedload(User.facility))
        .filter((User.username == username_or_email) | (User.email == username_or_email))
        .first()
    )
    if not user or not verify_password(password, user.hashed_password):
        return None
    if not user.is_active:
        return None
    user.last_login = datetime.now(timezone.utc)
    db.add(
        AuditLog(
            user_id=user.id,
            action="LOGIN",
            entity_type="user",
            entity_id=user.id,
            details=f"User {user.username} logged in.",
        )
    )
    db.commit()
    db.refresh(user)
    return user


def create_user_account(
    db: Session,
    email: str,
    username: str,
    full_name: str,
    password: str,
    role_id: int,
    customer_id: int | None = None,
    facility_id: int | None = None,
    phone: str | None = None,
    department: str | None = None,
    is_active: bool = True,
) -> User:
    user = User(
        email=email.strip().lower(),
        username=username.strip(),
        full_name=full_name.strip(),
        hashed_password=get_password_hash(password),
        role_id=role_id,
        customer_id=customer_id,
        facility_id=facility_id,
        phone=phone,
        department=department,
        is_active=is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.customer), joinedload(User.facility))
        .filter(User.id == user.id)
        .first()
    )


def log_audit(
    db: Session,
    user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    details: str | None = None,
) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
        )
    )
    db.commit()
