from typing import Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.dependencies.permissions import (
    ROLE_LOGISTICS_MANAGER,
    ROLE_SUPER_ADMIN,
    ROLE_SUPPLY_CHAIN_MANAGER,
    ensure_customer_access,
    is_customer_user,
    require_roles,
)
from app.models.project import Project
from app.models.shipment import Shipment
from app.models.user import User
from app.schemas.shipment import ShipmentCreate, ShipmentOut, ShipmentUpdate
from app.services.notification_service import notify_roles
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/shipments", tags=["Logistics & Shipments"])


def _serialize_shipment(s: Shipment) -> ShipmentOut:
    return ShipmentOut(
        id=s.id,
        shipment_number=s.shipment_number,
        project_id=s.project_id,
        work_order_id=s.work_order_id,
        customer_id=s.customer_id,
        facility_id=s.facility_id,
        carrier=s.carrier,
        tracking_number=s.tracking_number,
        origin=s.origin,
        destination=s.destination,
        dispatch_date=s.dispatch_date,
        expected_delivery_date=s.expected_delivery_date,
        actual_delivery_date=s.actual_delivery_date,
        status=s.status,
        customs_status=s.customs_status,
        customs_milestone=s.customs_milestone,
        delivery_exception=s.delivery_exception,
        package_count=s.package_count,
        weight_kg=s.weight_kg,
        notes=s.notes,
        created_at=s.created_at,
        updated_at=s.updated_at,
        project_name=s.project.name if s.project else None,
        customer_name=s.customer.name if s.customer else None,
        facility_name=s.facility.name if s.facility else None,
    )


@router.get("")
def list_shipments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    project_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(Shipment)
        .join(Project, Shipment.project_id == Project.id)
        .options(joinedload(Shipment.project), joinedload(Shipment.customer), joinedload(Shipment.facility))
    )
    if is_customer_user(current_user):
        query = query.filter(
            (Shipment.customer_id == current_user.customer_id) | (Project.customer_id == current_user.customer_id)
        )
    if status_filter:
        query = query.filter(Shipment.status == status_filter)
    if project_id is not None:
        query = query.filter(Shipment.project_id == project_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (Shipment.shipment_number.ilike(term))
            | (Shipment.tracking_number.ilike(term))
            | (Shipment.carrier.ilike(term))
        )
    query = query.order_by(Shipment.id.desc())
    return paginate_query(query, page, page_size, _serialize_shipment)


@router.post("", response_model=ShipmentOut, status_code=status.HTTP_201_CREATED)
def create_shipment(
    payload: ShipmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_LOGISTICS_MANAGER, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    data = payload.model_dump()
    if not data.get("shipment_number"):
        data["shipment_number"] = f"SHP-{uuid.uuid4().hex[:6].upper()}"
    if data.get("customer_id") is None:
        data["customer_id"] = project.customer_id
    if data.get("facility_id") is None:
        data["facility_id"] = project.facility_id

    shipment = Shipment(**data)
    db.add(shipment)
    db.commit()
    shipment = (
        db.query(Shipment)
        .options(joinedload(Shipment.project), joinedload(Shipment.customer), joinedload(Shipment.facility))
        .filter(Shipment.id == shipment.id)
        .first()
    )
    return _serialize_shipment(shipment)


@router.put("/{shipment_id}", response_model=ShipmentOut)
def update_shipment(
    shipment_id: int,
    payload: ShipmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_LOGISTICS_MANAGER, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found.")
    old_status = shipment.status
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(shipment, k, v)
    db.commit()
    shipment = (
        db.query(Shipment)
        .options(joinedload(Shipment.project), joinedload(Shipment.customer), joinedload(Shipment.facility))
        .filter(Shipment.id == shipment_id)
        .first()
    )
    if shipment.status == "Delayed" and old_status != "Delayed":
        notify_roles(
            db,
            ["Logistics Manager", "Project Manager", "Customer"],
            title=f"Shipment Delayed: {shipment.shipment_number}",
            message=f"Shipment {shipment.shipment_number} via {shipment.carrier} is delayed. {shipment.delivery_exception or ''}",
            category="shipment_delay",
            severity="warning",
            related_entity_type="shipment",
            related_entity_id=shipment.id,
            link_path="/logistics",
        )
    return _serialize_shipment(shipment)


@router.get("/{shipment_id}", response_model=ShipmentOut)
def get_shipment(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shipment = (
        db.query(Shipment)
        .options(joinedload(Shipment.project), joinedload(Shipment.customer), joinedload(Shipment.facility))
        .filter(Shipment.id == shipment_id)
        .first()
    )
    if not shipment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found.")
    cust_id = shipment.customer_id or (shipment.project.customer_id if shipment.project else None)
    ensure_customer_access(cust_id, current_user)
    return _serialize_shipment(shipment)
