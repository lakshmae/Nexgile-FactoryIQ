from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import (
    ROLE_ENGINEERING_MANAGER,
    ROLE_PRODUCTION_MANAGER,
    ROLE_PRODUCTION_OPERATOR,
    ROLE_PROJECT_MANAGER,
    ROLE_SUPER_ADMIN,
    ensure_customer_access,
    is_customer_user,
    require_roles,
)
from app.models.production import WorkOrder
from app.models.project import Project
from app.models.user import User
from app.schemas.production import WorkOrderCreate, WorkOrderOut, WorkOrderUpdate
from app.services.notification_service import notify_roles
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/work-orders", tags=["Work Orders"])


def _serialize_wo(wo: WorkOrder) -> WorkOrderOut:
    pct = round((wo.completed_quantity / wo.target_quantity) * 100.0, 2) if wo.target_quantity > 0 else 0.0
    return WorkOrderOut(
        id=wo.id,
        work_order_number=wo.work_order_number,
        project_id=wo.project_id,
        facility_id=wo.facility_id,
        production_line_id=wo.production_line_id,
        product_name=wo.product_name,
        part_number=wo.part_number,
        target_quantity=wo.target_quantity,
        completed_quantity=wo.completed_quantity,
        stage=wo.stage,
        status=wo.status,
        cycle_time_minutes=wo.cycle_time_minutes,
        bottleneck_notes=wo.bottleneck_notes,
        planned_start=wo.planned_start,
        planned_end=wo.planned_end,
        actual_start=wo.actual_start,
        actual_end=wo.actual_end,
        assigned_operator_id=wo.assigned_operator_id,
        created_at=wo.created_at,
        updated_at=wo.updated_at,
        project_name=wo.project.name if wo.project else None,
        facility_name=wo.facility.name if wo.facility else None,
        line_name=wo.production_line.name if wo.production_line else None,
        progress_pct=min(100.0, pct),
    )


@router.get("")
def list_work_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    project_id: Optional[int] = None,
    facility_id: Optional[int] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    stage: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(WorkOrder)
        .join(Project, WorkOrder.project_id == Project.id)
        .options(joinedload(WorkOrder.project), joinedload(WorkOrder.facility), joinedload(WorkOrder.production_line))
    )
    if is_customer_user(current_user):
        query = query.filter(Project.customer_id == current_user.customer_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((WorkOrder.work_order_number.ilike(term)) | (WorkOrder.product_name.ilike(term)))
    if project_id is not None:
        query = query.filter(WorkOrder.project_id == project_id)
    if facility_id is not None:
        query = query.filter(WorkOrder.facility_id == facility_id)
    if status_filter:
        query = query.filter(WorkOrder.status == status_filter)
    if stage:
        query = query.filter(WorkOrder.stage == stage)

    query = query.order_by(WorkOrder.id.desc())
    return paginate_query(query, page, page_size, _serialize_wo)


@router.post("", response_model=WorkOrderOut, status_code=status.HTTP_201_CREATED)
def create_work_order(
    payload: WorkOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER, ROLE_PRODUCTION_MANAGER, ROLE_ENGINEERING_MANAGER)
    ),
):
    if db.query(WorkOrder).filter(WorkOrder.work_order_number == payload.work_order_number).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Work order number already exists.")
    if not db.query(Project).filter(Project.id == payload.project_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    wo = WorkOrder(**payload.model_dump())
    db.add(wo)
    db.commit()
    wo = (
        db.query(WorkOrder)
        .options(joinedload(WorkOrder.project), joinedload(WorkOrder.facility), joinedload(WorkOrder.production_line))
        .filter(WorkOrder.id == wo.id)
        .first()
    )
    return _serialize_wo(wo)


@router.get("/{work_order_id}", response_model=WorkOrderOut)
def get_work_order(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wo = (
        db.query(WorkOrder)
        .options(joinedload(WorkOrder.project), joinedload(WorkOrder.facility), joinedload(WorkOrder.production_line))
        .filter(WorkOrder.id == work_order_id)
        .first()
    )
    if not wo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work order not found.")
    ensure_customer_access(wo.project.customer_id if wo.project else None, current_user)
    return _serialize_wo(wo)


@router.put("/{work_order_id}", response_model=WorkOrderOut)
def update_work_order(
    work_order_id: int,
    payload: WorkOrderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            ROLE_SUPER_ADMIN,
            ROLE_PROJECT_MANAGER,
            ROLE_PRODUCTION_MANAGER,
            ROLE_PRODUCTION_OPERATOR,
            ROLE_ENGINEERING_MANAGER,
        )
    ),
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id).first()
    if not wo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work order not found.")
    old_status = wo.status
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(wo, k, v)
    db.commit()
    wo = (
        db.query(WorkOrder)
        .options(joinedload(WorkOrder.project), joinedload(WorkOrder.facility), joinedload(WorkOrder.production_line))
        .filter(WorkOrder.id == work_order_id)
        .first()
    )
    if wo.status == "Completed" and old_status != "Completed":
        notify_roles(
            db,
            ["Project Manager", "Quality Manager", "Logistics Manager"],
            title=f"Work Order Completed: {wo.work_order_number}",
            message=f"Work order {wo.work_order_number} ({wo.product_name}) completed {wo.completed_quantity}/{wo.target_quantity} units.",
            category="work_order_completed",
            severity="success",
            related_entity_type="work_order",
            related_entity_id=wo.id,
            link_path="/production",
        )
    return _serialize_wo(wo)


@router.delete("/{work_order_id}")
def delete_work_order(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_PROJECT_MANAGER, ROLE_PRODUCTION_MANAGER)),
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id).first()
    if not wo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work order not found.")
    db.delete(wo)
    db.commit()
    return {"message": "Work order deleted successfully."}
