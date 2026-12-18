from typing import Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.permissions import (
    ROLE_CUSTOMER,
    ROLE_SERVICE_ENGINEER,
    ROLE_SERVICE_MANAGER,
    ROLE_SUPER_ADMIN,
    is_customer_user,
    require_roles,
)
from app.models.service import RMARequest, RepairCase
from app.models.user import User
from app.schemas.service import RepairCaseCreate, RepairCaseOut, RepairCaseUpdate
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/repairs", tags=["Repair Management"])


def _serialize_repair(r: RepairCase) -> RepairCaseOut:
    return RepairCaseOut(
        id=r.id,
        case_number=r.case_number,
        rma_id=r.rma_id,
        customer_id=r.customer_id,
        technician_id=r.technician_id,
        product_name=r.product_name,
        serial_number=r.serial_number,
        diagnosis=r.diagnosis,
        repair_cost=r.repair_cost,
        quotation_amount=r.quotation_amount,
        customer_approval_status=r.customer_approval_status,
        repair_activities=r.repair_activities,
        final_test_result=r.final_test_result,
        outbound_tracking_number=r.outbound_tracking_number,
        status=r.status,
        created_at=r.created_at,
        updated_at=r.updated_at,
        customer_name=r.customer.name if r.customer else None,
        technician_name=r.technician.full_name if r.technician else None,
        rma_number=r.rma.rma_number if r.rma else None,
    )


@router.get("")
def list_repair_cases(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(ROLE_SUPER_ADMIN, ROLE_CUSTOMER, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER)
    ),
):
    query = db.query(RepairCase).options(
        joinedload(RepairCase.customer), joinedload(RepairCase.technician), joinedload(RepairCase.rma)
    )
    if is_customer_user(current_user):
        query = query.filter(RepairCase.customer_id == current_user.customer_id)
    if status_filter:
        query = query.filter(RepairCase.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((RepairCase.case_number.ilike(term)) | (RepairCase.product_name.ilike(term)))
    query = query.order_by(RepairCase.id.desc())
    return paginate_query(query, page, page_size, _serialize_repair)


@router.post("", response_model=RepairCaseOut, status_code=status.HTTP_201_CREATED)
def create_repair_case(
    payload: RepairCaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER)),
):
    data = payload.model_dump()
    if not data.get("case_number"):
        data["case_number"] = f"REP-{uuid.uuid4().hex[:6].upper()}"
    if data.get("rma_id") and not data.get("customer_id"):
        rma = db.query(RMARequest).filter(RMARequest.id == data["rma_id"]).first()
        if rma:
            data["customer_id"] = rma.customer_id
    case = RepairCase(**data)
    db.add(case)
    db.commit()
    case = (
        db.query(RepairCase)
        .options(joinedload(RepairCase.customer), joinedload(RepairCase.technician), joinedload(RepairCase.rma))
        .filter(RepairCase.id == case.id)
        .first()
    )
    return _serialize_repair(case)


@router.put("/{case_id}", response_model=RepairCaseOut)
def update_repair_case(
    case_id: int,
    payload: RepairCaseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(ROLE_SUPER_ADMIN, ROLE_CUSTOMER, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER)
    ),
):
    case = db.query(RepairCase).filter(RepairCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repair case not found.")
    if is_customer_user(current_user):
        if case.customer_id != current_user.customer_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
        # Customers may only approve/reject quotation
        if payload.customer_approval_status is not None:
            case.customer_approval_status = payload.customer_approval_status
    else:
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(case, k, v)
    db.commit()
    case = (
        db.query(RepairCase)
        .options(joinedload(RepairCase.customer), joinedload(RepairCase.technician), joinedload(RepairCase.rma))
        .filter(RepairCase.id == case_id)
        .first()
    )
    return _serialize_repair(case)
