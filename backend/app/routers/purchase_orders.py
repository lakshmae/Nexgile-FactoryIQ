from datetime import date
from typing import Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.permissions import INTERNAL_ROLES, ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER, require_roles
from app.models.inventory import InventoryItem, InventoryTransaction
from app.models.supplier import PurchaseOrder, PurchaseOrderItem, Supplier
from app.models.user import User
from app.schemas.inventory import (
    POItemOut,
    POReceiveRequest,
    PurchaseOrderCreate,
    PurchaseOrderOut,
    PurchaseOrderUpdate,
)
from app.services.notification_service import notify_roles
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/purchase-orders", tags=["Purchase Orders"])


def _serialize_po(po: PurchaseOrder) -> PurchaseOrderOut:
    return PurchaseOrderOut(
        id=po.id,
        po_number=po.po_number,
        supplier_id=po.supplier_id,
        project_id=po.project_id,
        facility_id=po.facility_id,
        status=po.status,
        order_date=po.order_date,
        expected_delivery_date=po.expected_delivery_date,
        actual_delivery_date=po.actual_delivery_date,
        total_amount=po.total_amount,
        notes=po.notes,
        created_at=po.created_at,
        updated_at=po.updated_at,
        supplier_name=po.supplier.name if po.supplier else None,
        items=[POItemOut.model_validate(i) for i in po.items],
    )


@router.get("")
def list_purchase_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    supplier_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(PurchaseOrder).options(joinedload(PurchaseOrder.supplier), joinedload(PurchaseOrder.items))
    if status_filter:
        query = query.filter(PurchaseOrder.status == status_filter)
    if supplier_id is not None:
        query = query.filter(PurchaseOrder.supplier_id == supplier_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(PurchaseOrder.po_number.ilike(term))
    query = query.order_by(PurchaseOrder.id.desc())
    return paginate_query(query, page, page_size, _serialize_po)


@router.post("", response_model=PurchaseOrderOut, status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    if not db.query(Supplier).filter(Supplier.id == payload.supplier_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
    po_number = payload.po_number or f"PO-{uuid.uuid4().hex[:6].upper()}"
    if db.query(PurchaseOrder).filter(PurchaseOrder.po_number == po_number).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="PO number already exists.")

    total_amount = round(sum(item.quantity * item.unit_price for item in payload.items), 2)
    po = PurchaseOrder(
        po_number=po_number,
        supplier_id=payload.supplier_id,
        project_id=payload.project_id,
        facility_id=payload.facility_id,
        status=payload.status,
        order_date=payload.order_date,
        expected_delivery_date=payload.expected_delivery_date,
        total_amount=total_amount,
        notes=payload.notes,
        created_by_id=current_user.id,
    )
    db.add(po)
    db.flush()

    for item in payload.items:
        db.add(
            PurchaseOrderItem(
                purchase_order_id=po.id,
                inventory_item_id=item.inventory_item_id,
                material_name=item.material_name,
                sku=item.sku,
                quantity=item.quantity,
                received_quantity=0.0,
                unit_price=item.unit_price,
                total_price=round(item.quantity * item.unit_price, 2),
            )
        )
    db.commit()
    po = (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.supplier), joinedload(PurchaseOrder.items))
        .filter(PurchaseOrder.id == po.id)
        .first()
    )
    return _serialize_po(po)


@router.put("/{po_id}", response_model=PurchaseOrderOut)
def update_purchase_order(
    po_id: int,
    payload: PurchaseOrderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id).first()
    if not po:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found.")
    old_status = po.status
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(po, k, v)
    if payload.status == "Approved" and old_status != "Approved":
        po.approved_by_id = current_user.id
    db.commit()
    po = (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.supplier), joinedload(PurchaseOrder.items))
        .filter(PurchaseOrder.id == po_id)
        .first()
    )
    if po.status != old_status:
        notify_roles(
            db,
            ["Supply Chain Manager", "Logistics Manager"],
            title=f"PO Status Updated: {po.po_number}",
            message=f"Purchase order {po.po_number} status changed to {po.status}.",
            category="purchase_order",
            severity="info",
            related_entity_type="purchase_order",
            related_entity_id=po.id,
            link_path="/supply-chain",
        )
    return _serialize_po(po)


@router.post("/{po_id}/receive", response_model=PurchaseOrderOut)
def receive_purchase_order_items(
    po_id: int,
    payload: POReceiveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    po = (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.items))
        .filter(PurchaseOrder.id == po_id)
        .first()
    )
    if not po:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found.")

    item_map = {item.id: item for item in po.items}
    for req_item in payload.items:
        po_item = item_map.get(req_item.item_id)
        if not po_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"PO item {req_item.item_id} not found.")
        po_item.received_quantity += req_item.received_quantity

        if po_item.inventory_item_id:
            inv = db.query(InventoryItem).filter(InventoryItem.id == po_item.inventory_item_id).first()
            if inv:
                prev = inv.total_stock
                inv.total_stock = round(inv.total_stock + req_item.received_quantity, 2)
                db.add(
                    InventoryTransaction(
                        inventory_item_id=inv.id,
                        transaction_type="Stock In",
                        quantity=req_item.received_quantity,
                        previous_stock=prev,
                        new_stock=inv.total_stock,
                        reference_type="purchase_order",
                        reference_id=po.id,
                        to_location=inv.warehouse_location,
                        notes=f"Received from {po.po_number}",
                        performed_by_id=current_user.id,
                    )
                )

    all_received = all(i.received_quantity >= i.quantity for i in po.items) if po.items else False
    any_received = any(i.received_quantity > 0 for i in po.items)
    if all_received:
        po.status = "Completed"
        po.actual_delivery_date = date.today()
    elif any_received:
        po.status = "Partially Received"

    db.commit()
    po = (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.supplier), joinedload(PurchaseOrder.items))
        .filter(PurchaseOrder.id == po_id)
        .first()
    )
    notify_roles(
        db,
        ["Supply Chain Manager", "Production Manager"],
        title=f"Materials Received: {po.po_number}",
        message=f"Purchase order {po.po_number} updated to {po.status}; inventory balances updated.",
        category="purchase_order",
        severity="success",
        related_entity_type="purchase_order",
        related_entity_id=po.id,
        link_path="/inventory",
    )
    return _serialize_po(po)
