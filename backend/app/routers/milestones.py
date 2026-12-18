from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import (
    ROLE_ENGINEERING_MANAGER,
    ROLE_PROJECT_MANAGER,
    ROLE_SUPER_ADMIN,
    ensure_customer_access,
    is_customer_user,
    require_roles,
)
from app.models.project import Milestone, Project
from app.models.user import User
from app.schemas.project import MilestoneCreate, MilestoneOut, MilestoneUpdate
from app.services.notification_service import notify_roles
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api", tags=["Milestones"])


def _serialize_milestone(m: Milestone) -> MilestoneOut:
    today = date.today()
    overdue = m.status != "Completed" and m.planned_date < today
    return MilestoneOut(
        id=m.id,
        project_id=m.project_id,
        title=m.title,
        description=m.description,
        owner_id=m.owner_id,
        planned_date=m.planned_date,
        actual_date=m.actual_date,
        status=m.status,
        dependency_milestone_id=m.dependency_milestone_id,
        created_at=m.created_at,
        updated_at=m.updated_at,
        owner_name=m.owner.full_name if m.owner else None,
        project_name=m.project.name if m.project else None,
        is_overdue=overdue,
    )


@router.get("/projects/{project_id}/milestones")
def list_project_milestones(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    ensure_customer_access(project.customer_id, current_user)
    rows = (
        db.query(Milestone)
        .options(joinedload(Milestone.owner), joinedload(Milestone.project))
        .filter(Milestone.project_id == project_id)
        .order_by(Milestone.planned_date.asc())
        .all()
    )
    return [_serialize_milestone(m) for m in rows]


@router.get("/milestones")
def list_all_milestones(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_id: Optional[int] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    overdue_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Milestone).join(Project, Milestone.project_id == Project.id).options(
        joinedload(Milestone.owner), joinedload(Milestone.project)
    )
    if is_customer_user(current_user):
        query = query.filter(Project.customer_id == current_user.customer_id)
    if project_id is not None:
        query = query.filter(Milestone.project_id == project_id)
    if status_filter:
        query = query.filter(Milestone.status == status_filter)
    if overdue_only:
        query = query.filter(Milestone.status != "Completed", Milestone.planned_date < date.today())
    query = query.order_by(Milestone.planned_date.asc())
    return paginate_query(query, page, page_size, _serialize_milestone)


@router.post("/milestones", response_model=MilestoneOut, status_code=status.HTTP_201_CREATED)
def create_milestone(
    payload: MilestoneCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER, ROLE_ENGINEERING_MANAGER)),
):
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    m = Milestone(**payload.model_dump())
    db.add(m)
    db.commit()
    m = (
        db.query(Milestone)
        .options(joinedload(Milestone.owner), joinedload(Milestone.project))
        .filter(Milestone.id == m.id)
        .first()
    )
    return _serialize_milestone(m)


@router.put("/milestones/{milestone_id}", response_model=MilestoneOut)
def update_milestone(
    milestone_id: int,
    payload: MilestoneUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER, ROLE_ENGINEERING_MANAGER)),
):
    m = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found.")
    old_status = m.status
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(m, k, v)
    db.commit()
    m = (
        db.query(Milestone)
        .options(joinedload(Milestone.owner), joinedload(Milestone.project))
        .filter(Milestone.id == milestone_id)
        .first()
    )
    if m.status == "Overdue" and old_status != "Overdue":
        notify_roles(
            db,
            ["Project Manager", "Super Admin"],
            title=f"Milestone Delayed: {m.title}",
            message=f"Milestone '{m.title}' for project '{m.project.name if m.project else ''}' is marked Overdue.",
            category="milestone_delay",
            severity="warning",
            related_entity_type="milestone",
            related_entity_id=m.id,
            link_path=f"/projects/{m.project_id}",
        )
    return _serialize_milestone(m)


@router.delete("/milestones/{milestone_id}")
def delete_milestone(
    milestone_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER)),
):
    m = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found.")
    db.delete(m)
    db.commit()
    return {"message": "Milestone deleted successfully."}
