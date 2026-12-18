from sqlalchemy.orm import Session
from app.models.notification import Notification
from app.models.user import Role, User


def create_notification(
    db: Session,
    title: str,
    message: str,
    category: str,
    severity: str = "info",
    user_id: int | None = None,
    target_role: str | None = None,
    related_entity_type: str | None = None,
    related_entity_id: int | None = None,
    link_path: str | None = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        target_role=target_role,
        title=title,
        message=message,
        category=category,
        severity=severity,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        link_path=link_path,
        is_read=False,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif


def notify_roles(
    db: Session,
    role_names: list[str],
    title: str,
    message: str,
    category: str,
    severity: str = "info",
    related_entity_type: str | None = None,
    related_entity_id: int | None = None,
    link_path: str | None = None,
) -> list[Notification]:
    users = (
        db.query(User)
        .join(Role, User.role_id == Role.id)
        .filter(Role.name.in_(role_names), User.is_active.is_(True))
        .all()
    )
    created = []
    for u in users:
        n = Notification(
            user_id=u.id,
            target_role=u.role.name if u.role else None,
            title=title,
            message=message,
            category=category,
            severity=severity,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
            link_path=link_path,
            is_read=False,
        )
        db.add(n)
        created.append(n)
    if created:
        db.commit()
    return created
