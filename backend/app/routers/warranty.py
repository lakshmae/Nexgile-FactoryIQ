from typing import Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.permissions import (
    INTERNAL_ROLES,
    ROLE_CUSTOMER,
    ROLE_SERVICE_ENGINEER,
    ROLE_SERVICE_MANAGER,
    ROLE_SUPER_ADMIN,
    ROLE_SUPPLY_CHAIN_MANAGER,
    is_customer_user,
    require_roles,
)
from app.models.service import RMARequest, RepairCase, SparePart, SparePartOrder, WarrantyClaim
from app.models.user import User
from app.schemas.service import (
    SparePartCreate,
    SparePartOrderCreate,
    SparePartOrderOut,
    SparePartOrderUpdate,
    SparePartOut,
    SparePartUpdate,
    WarrantyClaimCreate,
    WarrantyClaimOut,
    WarrantyClaimUpdate,
)
from app.services.notification_service import notify_roles
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api", tags=["Warranty & Spare Parts"])


def _serialize_claim(w: WarrantyClaim) -> WarrantyClaimOut:
    valid = w.warranty_start_date <= w.claim_date <= w.warranty_end_date
    return WarrantyClaimOut(
        id=w.id,
        claim_number=w.claim_number,
        customer_id=w.customer_id,
        project_id=w.project_id,
        product_name=w.product_name,
        serial_number=w.serial_number,
        warranty_start_date=w.warranty_start_date,
        warranty_end_date=w.warranty_end_date,
        claim_date=w.claim_date,
        issue_description=w.issue_description,
        claim_amount=w.claim_amount,
        status=w.status,
        resolution_notes=w.resolution_notes,
        reviewed_by_id=w.reviewed_by_id,
        is_within_warranty=valid,
        created_at=w.created_at,
        updated_at=w.updated_at,
        customer_name=w.customer.name if w.customer else None,
    )


@router.get("/after-sales/dashboard")
def after_sales_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_CUSTOMER, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER)),
):
    rma_q = db.query(RMARequest)
    rep_q = db.query(RepairCase)
    war_q = db.query(WarrantyClaim)
    if is_customer_user(current_user):
        rma_q = rma_q.filter(RMARequest.customer_id == current_user.customer_id)
        rep_q = rep_q.filter(RepairCase.customer_id == current_user.customer_id)
        war_q = war_q.filter(WarrantyClaim.customer_id == current_user.customer_id)

    total_rma = rma_q.count()
    pending_rma = rma_q.filter(RMARequest.status.in_(["Submitted", "Under Review"])).count()
    open_repairs = rep_q.filter(RepairCase.status.notin_(["Completed", "Shipped"])).count()
    completed_repairs = rep_q.filter(RepairCase.status.in_(["Completed", "Shipped"])).count()
    active_claims = war_q.filter(WarrantyClaim.status.in_(["Submitted", "Under Review"])).count()
    approved_claims = war_q.filter(WarrantyClaim.status == "Approved").count()
    parts = db.query(SparePart).all()
    available_parts = sum(1 for p in parts if p.stock_quantity > 0)

    return {
        "total_rma_requests": total_rma,
        "pending_rma_requests": pending_rma,
        "open_repair_cases": open_repairs,
        "completed_repairs": completed_repairs,
        "active_warranty_claims": active_claims,
        "approved_warranty_claims": approved_claims,
        "spare_parts_total": len(parts),
        "spare_parts_available": available_parts,
    }


@router.get("/warranty")
def list_warranty_claims(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_CUSTOMER, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER)),
):
    query = db.query(WarrantyClaim).options(joinedload(WarrantyClaim.customer))
    if is_customer_user(current_user):
        query = query.filter(WarrantyClaim.customer_id == current_user.customer_id)
    if status_filter:
        query = query.filter(WarrantyClaim.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (WarrantyClaim.claim_number.ilike(term))
            | (WarrantyClaim.product_name.ilike(term))
            | (WarrantyClaim.serial_number.ilike(term))
        )
    query = query.order_by(WarrantyClaim.id.desc())
    return paginate_query(query, page, page_size, _serialize_claim)


@router.post("/warranty", response_model=WarrantyClaimOut, status_code=status.HTTP_201_CREATED)
def create_warranty_claim(
    payload: WarrantyClaimCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_CUSTOMER, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER)),
):
    data = payload.model_dump()
    if is_customer_user(current_user):
        data["customer_id"] = current_user.customer_id
    elif not data.get("customer_id"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="customer_id is required.")

    if not data.get("claim_number"):
        data["claim_number"] = f"WRN-{uuid.uuid4().hex[:6].upper()}"

    claim = WarrantyClaim(**data)
    db.add(claim)
    db.commit()
    claim = db.query(WarrantyClaim).options(joinedload(WarrantyClaim.customer)).filter(WarrantyClaim.id == claim.id).first()
    notify_roles(
        db,
        ["Service Manager", "Quality Manager"],
        title=f"New Warranty Claim: {claim.claim_number}",
        message=f"Claim submitted for {claim.product_name} (S/N: {claim.serial_number}).",
        category="warranty",
        severity="info",
        related_entity_type="warranty_claim",
        related_entity_id=claim.id,
        link_path="/after-sales",
    )
    return _serialize_claim(claim)


@router.put("/warranty/{claim_id}", response_model=WarrantyClaimOut)
def update_warranty_claim(
    claim_id: int,
    payload: WarrantyClaimUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SERVICE_MANAGER)),
):
    claim = db.query(WarrantyClaim).filter(WarrantyClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warranty claim not found.")
    old_status = claim.status
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(claim, k, v)
    if payload.status in ("Approved", "Rejected", "Resolved"):
        claim.reviewed_by_id = current_user.id
    db.commit()
    claim = db.query(WarrantyClaim).options(joinedload(WarrantyClaim.customer)).filter(WarrantyClaim.id == claim_id).first()
    if claim.status != old_status:
        notify_roles(
            db,
            ["Customer", "Service Manager"],
            title=f"Warranty Claim {claim.status}: {claim.claim_number}",
            message=f"Warranty claim {claim.claim_number} status updated to {claim.status}.",
            category="warranty",
            severity="success" if claim.status == "Approved" else "info",
            related_entity_type="warranty_claim",
            related_entity_id=claim.id,
            link_path="/after-sales",
        )
    return _serialize_claim(claim)


# --- SPARE PARTS ---
def _serialize_part(p: SparePart) -> SparePartOut:
    return SparePartOut(
        id=p.id,
        part_number=p.part_number,
        name=p.name,
        category=p.category,
        compatible_products=p.compatible_products,
        stock_quantity=p.stock_quantity,
        minimum_stock=p.minimum_stock,
        unit_price=p.unit_price,
        warehouse_location=p.warehouse_location,
        lead_time_days=p.lead_time_days,
        is_low_stock=p.stock_quantity <= p.minimum_stock,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


@router.get("/spare-parts")
def list_spare_parts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES, ROLE_CUSTOMER)),
):
    query = db.query(SparePart)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (SparePart.part_number.ilike(term))
            | (SparePart.name.ilike(term))
            | (SparePart.compatible_products.ilike(term))
        )
    query = query.order_by(SparePart.name.asc())
    return paginate_query(query, page, page_size, _serialize_part)


@router.post("/spare-parts", response_model=SparePartOut, status_code=status.HTTP_201_CREATED)
def create_spare_part(
    payload: SparePartCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SERVICE_MANAGER, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    if db.query(SparePart).filter(SparePart.part_number == payload.part_number).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Part number already exists.")
    part = SparePart(**payload.model_dump())
    db.add(part)
    db.commit()
    db.refresh(part)
    return _serialize_part(part)


@router.put("/spare-parts/{part_id}", response_model=SparePartOut)
def update_spare_part(
    part_id: int,
    payload: SparePartUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SERVICE_MANAGER, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    part = db.query(SparePart).filter(SparePart.id == part_id).first()
    if not part:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Spare part not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(part, k, v)
    db.commit()
    db.refresh(part)
    return _serialize_part(part)


@router.get("/spare-part-orders")
def list_spare_part_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER, ROLE_CUSTOMER)),
):
    query = db.query(SparePartOrder).options(joinedload(SparePartOrder.spare_part))
    if is_customer_user(current_user):
        query = query.filter(SparePartOrder.customer_id == current_user.customer_id)
    query = query.order_by(SparePartOrder.id.desc())
    return paginate_query(
        query,
        page,
        page_size,
        lambda o: SparePartOrderOut(
            id=o.id,
            order_number=o.order_number,
            spare_part_id=o.spare_part_id,
            repair_case_id=o.repair_case_id,
            customer_id=o.customer_id,
            quantity=o.quantity,
            total_price=o.total_price,
            status=o.status,
            expected_delivery_date=o.expected_delivery_date,
            created_at=o.created_at,
            part_name=o.spare_part.name if o.spare_part else None,
            part_number=o.spare_part.part_number if o.spare_part else None,
        ),
    )


@router.post("/spare-part-orders", response_model=SparePartOrderOut, status_code=status.HTTP_201_CREATED)
def create_spare_part_order(
    payload: SparePartOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(ROLE_SUPER_ADMIN, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER, ROLE_CUSTOMER)
    ),
):
    part = db.query(SparePart).filter(SparePart.id == payload.spare_part_id).first()
    if not part:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Spare part not found.")
    if part.stock_quantity < payload.quantity:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient spare part stock.")
    part.stock_quantity -= payload.quantity
    cust_id = current_user.customer_id if is_customer_user(current_user) else payload.customer_id
    order = SparePartOrder(
        order_number=f"SPO-{uuid.uuid4().hex[:6].upper()}",
        spare_part_id=part.id,
        repair_case_id=payload.repair_case_id,
        customer_id=cust_id,
        quantity=payload.quantity,
        total_price=round(payload.quantity * part.unit_price, 2),
        status="Pending",
        ordered_by_id=current_user.id,
        expected_delivery_date=payload.expected_delivery_date,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return SparePartOrderOut(
        id=order.id,
        order_number=order.order_number,
        spare_part_id=order.spare_part_id,
        repair_case_id=order.repair_case_id,
        customer_id=order.customer_id,
        quantity=order.quantity,
        total_price=order.total_price,
        status=order.status,
        expected_delivery_date=order.expected_delivery_date,
        created_at=order.created_at,
        part_name=part.name,
        part_number=part.part_number,
    )


@router.put("/spare-part-orders/{order_id}", response_model=SparePartOrderOut)
def update_spare_part_order(
    order_id: int,
    payload: SparePartOrderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SERVICE_MANAGER, ROLE_SERVICE_ENGINEER)),
):
    order = db.query(SparePartOrder).options(joinedload(SparePartOrder.spare_part)).filter(SparePartOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Spare part order not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(order, k, v)
    db.commit()
    db.refresh(order)
    return SparePartOrderOut(
        id=order.id,
        order_number=order.order_number,
        spare_part_id=order.spare_part_id,
        repair_case_id=order.repair_case_id,
        customer_id=order.customer_id,
        quantity=order.quantity,
        total_price=order.total_price,
        status=order.status,
        expected_delivery_date=order.expected_delivery_date,
        created_at=order.created_at,
        part_name=order.spare_part.name if order.spare_part else None,
        part_number=order.spare_part.part_number if order.spare_part else None,
    )
