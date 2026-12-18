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
from app.models.project import Project, ProjectMember
from app.models.user import User
from app.schemas.project import (
    ProjectCreate,
    ProjectMemberCreate,
    ProjectMemberOut,
    ProjectOut,
    ProjectUpdate,
)
from app.services.auth_service import log_audit
from app.services.notification_service import notify_roles
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/projects", tags=["Projects"])


def _serialize_project(p: Project) -> ProjectOut:
    return ProjectOut(
        id=p.id,
        project_code=p.project_code,
        name=p.name,
        customer_id=p.customer_id,
        description=p.description,
        project_manager_id=p.project_manager_id,
        facility_id=p.facility_id,
        start_date=p.start_date,
        expected_end_date=p.expected_end_date,
        actual_end_date=p.actual_end_date,
        status=p.status,
        priority=p.priority,
        progress_percentage=p.progress_percentage,
        stage=p.stage,
        history_notes=p.history_notes,
        created_at=p.created_at,
        updated_at=p.updated_at,
        customer_name=p.customer.name if p.customer else None,
        project_manager_name=p.project_manager.full_name if p.project_manager else None,
        facility_name=p.facility.name if p.facility else None,
    )


@router.get("")
def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = None,
    customer_id: Optional[int] = None,
    facility_id: Optional[int] = None,
    sort_by: str = "id",
    sort_order: str = "desc",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Project).options(
        joinedload(Project.customer), joinedload(Project.project_manager), joinedload(Project.facility)
    )
    if is_customer_user(current_user):
        query = query.filter(Project.customer_id == current_user.customer_id)
    elif customer_id is not None:
        query = query.filter(Project.customer_id == customer_id)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter((Project.name.ilike(term)) | (Project.project_code.ilike(term)))
    if status_filter:
        query = query.filter(Project.status == status_filter)
    if priority:
        query = query.filter(Project.priority == priority)
    if facility_id is not None:
        query = query.filter(Project.facility_id == facility_id)

    sort_col = getattr(Project, sort_by, Project.id)
    query = query.order_by(sort_col.asc() if sort_order == "asc" else sort_col.desc())
    return paginate_query(query, page, page_size, _serialize_project)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER, ROLE_ENGINEERING_MANAGER)),
):
    if db.query(Project).filter(Project.project_code == payload.project_code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Project code already exists.")

    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)

    project = (
        db.query(Project)
        .options(joinedload(Project.customer), joinedload(Project.project_manager), joinedload(Project.facility))
        .filter(Project.id == project.id)
        .first()
    )
    log_audit(db, current_user.id, "CREATE_PROJECT", "project", project.id, f"Created project {project.project_code}")
    notify_roles(
        db,
        ["Project Manager", "Engineering Manager", "Production Manager"],
        title=f"New Project Created: {project.project_code}",
        message=f"Project '{project.name}' has been initialized in stage {project.stage}.",
        category="project",
        severity="info",
        related_entity_type="project",
        related_entity_id=project.id,
        link_path=f"/projects/{project.id}",
    )
    return _serialize_project(project)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = (
        db.query(Project)
        .options(joinedload(Project.customer), joinedload(Project.project_manager), joinedload(Project.facility))
        .filter(Project.id == project_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    ensure_customer_access(project.customer_id, current_user)
    return _serialize_project(project)


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER, ROLE_ENGINEERING_MANAGER)),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    old_status = project.status
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(project, k, v)
    db.commit()

    project = (
        db.query(Project)
        .options(joinedload(Project.customer), joinedload(Project.project_manager), joinedload(Project.facility))
        .filter(Project.id == project_id)
        .first()
    )
    if project.status == "Delayed" and old_status != "Delayed":
        notify_roles(
            db,
            ["Super Admin", "Project Manager", "Production Manager"],
            title=f"Project Delayed: {project.project_code}",
            message=f"Project '{project.name}' status changed to Delayed.",
            category="project_delay",
            severity="warning",
            related_entity_type="project",
            related_entity_id=project.id,
            link_path=f"/projects/{project.id}",
        )
    log_audit(db, current_user.id, "UPDATE_PROJECT", "project", project.id, f"Updated project {project.project_code}")
    return _serialize_project(project)


@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER)),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    if project.work_orders:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete project with active work orders. Remove or complete work orders first.",
        )
    db.delete(project)
    db.commit()
    log_audit(db, current_user.id, "DELETE_PROJECT", "project", project_id, f"Deleted project {project.project_code}")
    return {"message": "Project deleted successfully."}


@router.get("/{project_id}/members", response_model=list[ProjectMemberOut])
def list_project_members(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    ensure_customer_access(project.customer_id, current_user)
    members = (
        db.query(ProjectMember)
        .options(joinedload(ProjectMember.user).joinedload(User.role))
        .filter(ProjectMember.project_id == project_id)
        .all()
    )
    return [
        ProjectMemberOut(
            id=m.id,
            project_id=m.project_id,
            user_id=m.user_id,
            project_role=m.project_role,
            assigned_at=m.assigned_at,
            user_name=m.user.full_name if m.user else None,
            user_role=m.user.role.name if m.user and m.user.role else None,
        )
        for m in members
    ]


@router.post("/{project_id}/members", response_model=ProjectMemberOut, status_code=status.HTTP_201_CREATED)
def add_project_member(
    project_id: int,
    payload: ProjectMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER)),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    existing = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project_id, ProjectMember.user_id == payload.user_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already assigned to this project.")
    member = ProjectMember(project_id=project_id, user_id=payload.user_id, project_role=payload.project_role)
    db.add(member)
    db.commit()
    member = (
        db.query(ProjectMember)
        .options(joinedload(ProjectMember.user).joinedload(User.role))
        .filter(ProjectMember.id == member.id)
        .first()
    )
    return ProjectMemberOut(
        id=member.id,
        project_id=member.project_id,
        user_id=member.user_id,
        project_role=member.project_role,
        assigned_at=member.assigned_at,
        user_name=member.user.full_name if member.user else None,
        user_role=member.user.role.name if member.user and member.user.role else None,
    )


@router.delete("/{project_id}/members/{member_id}")
def remove_project_member(
    project_id: int,
    member_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER)),
):
    member = (
        db.query(ProjectMember)
        .filter(ProjectMember.id == member_id, ProjectMember.project_id == project_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project member not found.")
    db.delete(member)
    db.commit()
    return {"message": "Member removed from project."}
