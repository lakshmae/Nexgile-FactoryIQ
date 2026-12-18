from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.permissions import (
    INTERNAL_ROLES,
    ROLE_PRODUCTION_MANAGER,
    ROLE_SUPER_ADMIN,
    ROLE_SUPPLY_CHAIN_MANAGER,
    require_roles,
)
from app.models.inventory import Forecast, InventoryItem, InventoryTransaction
from app.models.supplier import PurchaseOrder, Supplier
from app.models.user import User
from app.schemas.inventory import (
    ForecastCreate,
    ForecastOut,
    InventoryItemCreate,
    InventoryItemOut,
    InventoryItemUpdate,
    InventoryTransactionCreate,
    InventoryTransactionOut,
)
from app.services.notification_service import notify_roles
from app.utils.pagination import paginate_query

router = APIRouter(prefix="/api/inventory", tags=["Inventory & Forecasts"])


def _serialize_item(item: InventoryItem) -> InventoryItemOut:
    return InventoryItemOut(
        id=item.id,
        sku=item.sku,
        name=item.name,
        category=item.category,
        unit_of_measure=item.unit_of_measure,
        facility_id=item.facility_id,
        supplier_id=item.supplier_id,
        warehouse_location=item.warehouse_location,
        total_stock=item.total_stock,
        allocated_stock=item.allocated_stock,
        minimum_stock=item.minimum_stock,
        maximum_stock=item.maximum_stock,
        unit_cost=item.unit_cost,
        available_stock=item.available_stock,
        low_stock_alert=item.low_stock_alert,
        created_at=item.created_at,
        updated_at=item.updated_at,
        facility_name=item.facility.name if item.facility else None,
    )


@router.get("/dashboard")
def supply_chain_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    items = db.query(InventoryItem).all()
    total_value = round(sum(i.total_stock * i.unit_cost for i in items), 2)
    low_stock_items = sum(1 for i in items if i.low_stock_alert)
    forecasts = db.query(Forecast).options(joinedload(Forecast.inventory_item)).all()
    shortages = sum(
        1
        for f in forecasts
        if f.inventory_item and f.expected_demand > f.inventory_item.available_stock
    )
    total_suppliers = db.query(Supplier).count()
    active_pos = db.query(PurchaseOrder).filter(PurchaseOrder.status.in_(["Approved", "Ordered", "Partially Received"])).count()
    pending_pos = db.query(PurchaseOrder).filter(PurchaseOrder.status.in_(["Draft", "Pending"])).count()

    return {
        "total_suppliers": total_suppliers,
        "active_purchase_orders": active_pos,
        "pending_purchase_orders": pending_pos,
        "total_inventory_items": len(items),
        "total_inventory_value": total_value,
        "low_stock_items": low_stock_items,
        "material_shortages": shortages,
    }


@router.get("")
def list_inventory(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    category: Optional[str] = None,
    low_stock_only: bool = False,
    facility_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(InventoryItem).options(joinedload(InventoryItem.facility))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((InventoryItem.name.ilike(term)) | (InventoryItem.sku.ilike(term)))
    if category:
        query = query.filter(InventoryItem.category == category)
    if facility_id is not None:
        query = query.filter(InventoryItem.facility_id == facility_id)
    if low_stock_only:
        query = query.filter((InventoryItem.total_stock - InventoryItem.allocated_stock) <= InventoryItem.minimum_stock)
    query = query.order_by(InventoryItem.id.desc())
    return paginate_query(query, page, page_size, _serialize_item)


@router.post("", response_model=InventoryItemOut, status_code=status.HTTP_201_CREATED)
def create_inventory_item(
    payload: InventoryItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER, ROLE_PRODUCTION_MANAGER)),
):
    if db.query(InventoryItem).filter(InventoryItem.sku == payload.sku).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="SKU already exists.")
    item = InventoryItem(**payload.model_dump())
    db.add(item)
    db.commit()
    item = db.query(InventoryItem).options(joinedload(InventoryItem.facility)).filter(InventoryItem.id == item.id).first()
    if item.low_stock_alert:
        notify_roles(
            db,
            ["Supply Chain Manager", "Production Manager"],
            title=f"Low Stock Alert: {item.sku}",
            message=f"{item.name} available stock ({item.available_stock}) is at or below minimum ({item.minimum_stock}).",
            category="low_inventory",
            severity="warning",
            related_entity_type="inventory_item",
            related_entity_id=item.id,
            link_path="/inventory",
        )
    return _serialize_item(item)


@router.put("/{item_id}", response_model=InventoryItemOut)
def update_inventory_item(
    item_id: int,
    payload: InventoryItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER, ROLE_PRODUCTION_MANAGER)),
):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory item not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    item = db.query(InventoryItem).options(joinedload(InventoryItem.facility)).filter(InventoryItem.id == item_id).first()
    return _serialize_item(item)


@router.get("/transactions")
def list_inventory_transactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    inventory_item_id: Optional[int] = None,
    transaction_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(InventoryTransaction).options(joinedload(InventoryTransaction.inventory_item))
    if inventory_item_id is not None:
        query = query.filter(InventoryTransaction.inventory_item_id == inventory_item_id)
    if transaction_type:
        query = query.filter(InventoryTransaction.transaction_type == transaction_type)
    query = query.order_by(InventoryTransaction.id.desc())
    return paginate_query(
        query,
        page,
        page_size,
        lambda t: InventoryTransactionOut(
            id=t.id,
            inventory_item_id=t.inventory_item_id,
            transaction_type=t.transaction_type,
            quantity=t.quantity,
            previous_stock=t.previous_stock,
            new_stock=t.new_stock,
            work_order_id=t.work_order_id,
            from_location=t.from_location,
            to_location=t.to_location,
            notes=t.notes,
            created_at=t.created_at,
            item_name=t.inventory_item.name if t.inventory_item else None,
            item_sku=t.inventory_item.sku if t.inventory_item else None,
        ),
    )


@router.post("/transactions", response_model=InventoryTransactionOut, status_code=status.HTTP_201_CREATED)
def create_inventory_transaction(
    payload: InventoryTransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER, ROLE_PRODUCTION_MANAGER)),
):
    item = db.query(InventoryItem).filter(InventoryItem.id == payload.inventory_item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory item not found.")

    prev = item.total_stock
    ttype = payload.transaction_type
    qty = payload.quantity

    if ttype == "Stock In":
        item.total_stock = round(item.total_stock + qty, 2)
    elif ttype == "Stock Out":
        if qty > item.total_stock:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient total stock.")
        item.total_stock = round(item.total_stock - qty, 2)
        if item.allocated_stock > item.total_stock:
            item.allocated_stock = item.total_stock
    elif ttype == "Allocation":
        if qty > item.available_stock:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient available stock to allocate.")
        item.allocated_stock = round(item.allocated_stock + qty, 2)
    elif ttype == "Material Transfer":
        if payload.to_location:
            item.warehouse_location = payload.to_location
    elif ttype == "Material Adjustment":
        item.total_stock = round(qty, 2)

    tx = InventoryTransaction(
        inventory_item_id=item.id,
        transaction_type=ttype,
        quantity=qty,
        previous_stock=prev,
        new_stock=item.total_stock,
        work_order_id=payload.work_order_id,
        from_location=payload.from_location or item.warehouse_location,
        to_location=payload.to_location or item.warehouse_location,
        notes=payload.notes,
        performed_by_id=current_user.id,
    )
    db.add(tx)
    db.commit()
    db.refresh(item)
    db.refresh(tx)

    if item.low_stock_alert:
        notify_roles(
            db,
            ["Supply Chain Manager", "Production Manager"],
            title=f"Low Stock Alert: {item.sku}",
            message=f"{item.name} available stock dropped to {item.available_stock} (min: {item.minimum_stock}).",
            category="low_inventory",
            severity="warning",
            related_entity_type="inventory_item",
            related_entity_id=item.id,
            link_path="/inventory",
        )

    return InventoryTransactionOut(
        id=tx.id,
        inventory_item_id=tx.inventory_item_id,
        transaction_type=tx.transaction_type,
        quantity=tx.quantity,
        previous_stock=tx.previous_stock,
        new_stock=tx.new_stock,
        work_order_id=tx.work_order_id,
        from_location=tx.from_location,
        to_location=tx.to_location,
        notes=tx.notes,
        created_at=tx.created_at,
        item_name=item.name,
        item_sku=item.sku,
    )


@router.get("/forecasts")
def list_forecasts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INTERNAL_ROLES)),
):
    query = db.query(Forecast).options(joinedload(Forecast.inventory_item)).order_by(Forecast.id.desc())
    return paginate_query(
        query,
        page,
        page_size,
        lambda f: ForecastOut(
            id=f.id,
            project_id=f.project_id,
            customer_id=f.customer_id,
            inventory_item_id=f.inventory_item_id,
            forecast_period=f.forecast_period,
            expected_demand=f.expected_demand,
            notes=f.notes,
            created_at=f.created_at,
            item_name=f.inventory_item.name if f.inventory_item else None,
            item_sku=f.inventory_item.sku if f.inventory_item else None,
            available_stock=f.inventory_item.available_stock if f.inventory_item else 0.0,
            shortage_quantity=max(
                0.0, round(f.expected_demand - (f.inventory_item.available_stock if f.inventory_item else 0.0), 2)
            ),
        ),
    )


@router.post("/forecasts", response_model=ForecastOut, status_code=status.HTTP_201_CREATED)
def create_forecast(
    payload: ForecastCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_SUPPLY_CHAIN_MANAGER)),
):
    inv = db.query(InventoryItem).filter(InventoryItem.id == payload.inventory_item_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory item not found.")
    forecast = Forecast(**payload.model_dump(), created_by_id=current_user.id)
    db.add(forecast)
    db.commit()
    db.refresh(forecast)
    shortage = max(0.0, round(forecast.expected_demand - inv.available_stock, 2))
    return ForecastOut(
        id=forecast.id,
        project_id=forecast.project_id,
        customer_id=forecast.customer_id,
        inventory_item_id=forecast.inventory_item_id,
        forecast_period=forecast.forecast_period,
        expected_demand=forecast.expected_demand,
        notes=forecast.notes,
        created_at=forecast.created_at,
        item_name=inv.name,
        item_sku=inv.sku,
        available_stock=inv.available_stock,
        shortage_quantity=shortage,
    )
