from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies.auth import create_access_token, get_current_user, get_password_hash, verify_password
from app.dependencies.permissions import ROLE_SUPER_ADMIN, require_roles
from app.models.user import Role, User
from app.schemas.user import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    TokenResponse,
    UserCreate,
    UserOut,
)
from app.services.auth_service import authenticate_user, create_user_account, log_audit

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
settings = get_settings()


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.username, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(
        data={
            "sub": str(user.id),
            "username": user.username,
            "role": user.role.name if user.role else "",
        }
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def admin_register_user(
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
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email or username already exists.",
        )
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
    log_audit(db, current_user.id, "CREATE_USER", "user", user.id, f"Registered {user.username}")
    return UserOut.model_validate(user)


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone
    if payload.department is not None:
        current_user.department = payload.department
    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    current_user.hashed_password = get_password_hash(payload.new_password)
    db.commit()
    log_audit(db, current_user.id, "CHANGE_PASSWORD", "user", current_user.id, "User changed password.")
    return {"message": "Password updated successfully."}


@router.post("/logout")
def logout(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    log_audit(db, current_user.id, "LOGOUT", "user", current_user.id, f"User {current_user.username} logged out.")
    return {"message": "Logged out successfully."}
