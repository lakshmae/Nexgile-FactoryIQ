from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SupplierBase(BaseModel):
    supplier_code: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=2, max_length=160)
    contact_name: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    country: Optional[str] = None
    category: Optional[str] = None
    status: str = "Active"
    lead_time_days: int = Field(14, ge=0)
    performance_score: float = Field(90.0, ge=0, le=100)
    on_time_rate: float = Field(92.0, ge=0, le=100)
    quality_rating: float = Field(95.0, ge=0, le=100)


class SupplierCreate(SupplierBase):
    pass


class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    country: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    lead_time_days: Optional[int] = Field(None, ge=0)
    performance_score: Optional[float] = Field(None, ge=0, le=100)
    on_time_rate: Optional[float] = Field(None, ge=0, le=100)
    quality_rating: Optional[float] = Field(None, ge=0, le=100)


class SupplierOut(SupplierBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class POItemInput(BaseModel):
    inventory_item_id: Optional[int] = None
    material_name: str
    sku: Optional[str] = None
    quantity: float = Field(..., gt=0)
    unit_price: float = Field(..., ge=0)


class POItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    purchase_order_id: int
    inventory_item_id: Optional[int] = None
    material_name: str
    sku: Optional[str] = None
    quantity: float
    received_quantity: float
    unit_price: float
    total_price: float


class PurchaseOrderCreate(BaseModel):
    po_number: Optional[str] = None
    supplier_id: int
    project_id: Optional[int] = None
    facility_id: Optional[int] = None
    status: str = "Draft"
    order_date: date
    expected_delivery_date: Optional[date] = None
    notes: Optional[str] = None
    items: List[POItemInput] = Field(default_factory=list)


class PurchaseOrderUpdate(BaseModel):
    status: Optional[str] = None
    expected_delivery_date: Optional[date] = None
    actual_delivery_date: Optional[date] = None
    notes: Optional[str] = None


class POReceiveItem(BaseModel):
    item_id: int
    received_quantity: float = Field(..., gt=0)


class POReceiveRequest(BaseModel):
    items: List[POReceiveItem]


class PurchaseOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    po_number: str
    supplier_id: int
    project_id: Optional[int] = None
    facility_id: Optional[int] = None
    status: str
    order_date: date
    expected_delivery_date: Optional[date] = None
    actual_delivery_date: Optional[date] = None
    total_amount: float
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    supplier_name: Optional[str] = None
    items: List[POItemOut] = Field(default_factory=list)


class InventoryItemBase(BaseModel):
    sku: str = Field(..., min_length=2, max_length=60)
    name: str = Field(..., min_length=2, max_length=160)
    category: str = "Raw Material"
    unit_of_measure: str = "pcs"
    facility_id: Optional[int] = None
    supplier_id: Optional[int] = None
    warehouse_location: Optional[str] = None
    total_stock: float = Field(0.0, ge=0)
    allocated_stock: float = Field(0.0, ge=0)
    minimum_stock: float = Field(50.0, ge=0)
    maximum_stock: float = Field(1000.0, ge=0)
    unit_cost: float = Field(0.0, ge=0)


class InventoryItemCreate(InventoryItemBase):
    pass


class InventoryItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    unit_of_measure: Optional[str] = None
    facility_id: Optional[int] = None
    supplier_id: Optional[int] = None
    warehouse_location: Optional[str] = None
    total_stock: Optional[float] = Field(None, ge=0)
    allocated_stock: Optional[float] = Field(None, ge=0)
    minimum_stock: Optional[float] = Field(None, ge=0)
    maximum_stock: Optional[float] = Field(None, ge=0)
    unit_cost: Optional[float] = Field(None, ge=0)


class InventoryItemOut(InventoryItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    available_stock: float
    low_stock_alert: bool
    created_at: datetime
    updated_at: datetime
    facility_name: Optional[str] = None


class InventoryTransactionCreate(BaseModel):
    inventory_item_id: int
    transaction_type: str = Field(..., pattern="^(Stock In|Stock Out|Material Transfer|Material Adjustment|Allocation)$")
    quantity: float = Field(..., gt=0)
    work_order_id: Optional[int] = None
    from_location: Optional[str] = None
    to_location: Optional[str] = None
    notes: Optional[str] = None


class InventoryTransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    inventory_item_id: int
    transaction_type: str
    quantity: float
    previous_stock: float
    new_stock: float
    work_order_id: Optional[int] = None
    from_location: Optional[str] = None
    to_location: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    item_name: Optional[str] = None
    item_sku: Optional[str] = None


class ForecastCreate(BaseModel):
    project_id: Optional[int] = None
    customer_id: Optional[int] = None
    inventory_item_id: int
    forecast_period: str = Field(..., min_length=2, max_length=40)
    expected_demand: float = Field(..., ge=0)
    notes: Optional[str] = None


class ForecastOut(ForecastCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    item_name: Optional[str] = None
    item_sku: Optional[str] = None
    available_stock: float = 0.0
    shortage_quantity: float = 0.0
