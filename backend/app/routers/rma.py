from typing import Optional
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import (
    ROLE_CUSTOMER,
    ROLE_LOGISTICS_MANAGER,
    ROLE_QUALITY_MANAGER,
    ROLE_SERVICE_ENGINEER,
    ROLE_SERVICE_MANAGER,
    ROLE_SUPER_ADMIN,
    ensure_customer_access,
    is_customer_user,
    require_roles,
)
from app.models.service import RMARequest
from app.models.user import User
from app.schemas.service import RMACreate, RMAOut, RMAUpdate
from app.services.notification_service import notify_roles
from app.utils.file_upload import save_upload_file
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/rma", tags=["RMA Management"])


def _serialize_rma(r: RMARequest) -> RMAOut:
    return RMAOut(
        id=r.id,
        rma_number=r.rma_number,
        customer_id=r.customer_id,
        project_id=r.project_id,
        product_name=r.product_name,
        serial_number=r.serial_number,
        issue_reason=r.issue_reason,
        issue_description=r.issue_description,
        supporting_image_path=r.supporting_image_path,
        status=r.status,
        return_tracking_number=r.return_tracking_number,
        assigned_engineer_id=r.assigned_engineer_id,
        reviewed_by_id=r.reviewed_by_id,
        review_notes=r.review_notes,
        created_at=r.created_at,
        updated_at=r.updated_at,
        customer_name=r.customer.name if r.customer else None,
        assigned_engineer_name=r.assigned_engineer.full_name if r.assigned_engineer else None,
    )


@router.get("")
def list_rmas(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            ROLE_SUPER_ADMIN,
            ROLE_CUSTOMER,
            ROLE_SERVICE_MANAGER,
            ROLE_SERVICE_ENGINEER,
            ROLE_LOGISTICS_MANAGER,
            ROLE_QUALITY_MANAGER,
        )
    ),
):
    query = db.query(RMARequest).options(joinedload(RMARequest.customer), joinedload(RMARequest.assigned_engineer))
    if is_customer_user(current_user):
        query = query.filter(RMARequest.customer_id == current_user.customer_id)
    if status_filter:
        query = query.filter(RMARequest.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((RMARequest.rma_number.ilike(term)) | (RMARequest.product_name.ilike(term)))
    query = query.order_by(RMARequest.id.desc())
    return paginate_query(query, page, page_size, _serialize_rma)


@router.post("", response_model=RMAOut, status_code=status.HTTP_201_CREATED)
def create_rma(
    payload: RMACreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(ROLE_SUPER_ADMIN, ROLE_CUSTOMER, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER)
    ),
):
    data = payload.model_dump()
    if is_customer_user(current_user):
        if not current_user.customer_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer account missing organization.")
        data["customer_id"] = current_user.customer_id
    elif not data.get("customer_id"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="customer_id is required.")

    if not data.get("rma_number"):
        data["rma_number"] = f"RMA-{uuid.uuid4().hex[:6].upper()}"

    rma = RMARequest(**data)
    db.add(rma)
    db.commit()
    rma = (
        db.query(RMARequest)
        .options(joinedload(RMARequest.customer), joinedload(RMARequest.assigned_engineer))
        .filter(RMARequest.id == rma.id)
        .first()
    )
    notify_roles(
        db,
        ["Service Manager", "Service Engineer"],
        title=f"New RMA Submitted: {rma.rma_number}",
        message=f"RMA for {rma.product_name} ({rma.issue_reason}) submitted.",
        category="rma",
        severity="warning",
        related_entity_type="rma",
        related_entity_id=rma.id,
        link_path="/after-sales",
    )
    return _serialize_rma(rma)


@router.put("/{rma_id}", response_model=RMAOut)
def update_rma(
    rma_id: int,
    payload: RMAUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER)),
):
    rma = db.query(RMARequest).filter(RMARequest.id == rma_id).first()
    if not rma:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RMA request not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(rma, k, v)
    if payload.status in ("Approved", "Rejected"):
        rma.reviewed_by_id = current_user.id
    db.commit()
    rma = (
        db.query(RMARequest)
        .options(joinedload(RMARequest.customer), joinedload(RMARequest.assigned_engineer))
        .filter(RMARequest.id == rma_id)
        .first()
    )
    return _serialize_rma(rma)


@router.post("/{rma_id}/image")
async def upload_rma_image(
    rma_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rma = db.query(RMARequest).filter(RMARequest.id == rma_id).first()
    if not rma:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RMA request not found.")
    ensure_customer_access(rma.customer_id, current_user)
    saved = await save_upload_file(file, subfolder="rma")
    rma.supporting_image_path = saved["file_path"]
    db.commit()
    return {"supporting_image_path": rma.supporting_image_path}
