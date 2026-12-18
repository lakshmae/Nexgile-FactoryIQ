from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.notification import Notification
from app.models.user import User
from app.schemas.document import NotificationOut
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    unread_only: bool = False,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role_name = current_user.role.name if current_user.role else ""
    query = db.query(Notification).filter(
        (Notification.user_id == current_user.id)
        | ((Notification.user_id.is_(None)) & ((Notification.target_role == role_name) | (Notification.target_role.is_(None))))
    )
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))
    if category:
        query = query.filter(Notification.category == category)
    query = query.order_by(Notification.created_at.desc(), Notification.id.desc())
    result = paginate_query(query, page, page_size, lambda n: NotificationOut.model_validate(n))
    unread_count = (
        db.query(Notification)
        .filter(
            (
                (Notification.user_id == current_user.id)
                | ((Notification.user_id.is_(None)) & ((Notification.target_role == role_name) | (Notification.target_role.is_(None))))
            ),
            Notification.is_read.is_(False),
        )
        .count()
    )
    result["unread_count"] = unread_count
    return result


@router.put("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(notif)
    return NotificationOut.model_validate(notif)


@router.put("/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role_name = current_user.role.name if current_user.role else ""
    now = datetime.now(timezone.utc)
    notifs = (
        db.query(Notification)
        .filter(
            (
                (Notification.user_id == current_user.id)
                | ((Notification.user_id.is_(None)) & ((Notification.target_role == role_name) | (Notification.target_role.is_(None))))
            ),
            Notification.is_read.is_(False),
        )
        .all()
    )
    for n in notifs:
        n.is_read = True
        n.read_at = now
    db.commit()
    return {"marked_read": len(notifs)}
