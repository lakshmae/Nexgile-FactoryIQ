from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ShipmentBase(BaseModel):
    shipment_number: Optional[str] = None
    project_id: int
    work_order_id: Optional[int] = None
    customer_id: Optional[int] = None
    facility_id: Optional[int] = None
    carrier: str = Field(..., min_length=2, max_length=100)
    tracking_number: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None
    dispatch_date: Optional[date] = None
    expected_delivery_date: Optional[date] = None
    actual_delivery_date: Optional[date] = None
    status: str = "Created"
    customs_status: Optional[str] = None
    customs_milestone: Optional[str] = None
    delivery_exception: Optional[str] = None
    package_count: int = Field(1, ge=1)
    weight_kg: float = Field(0.0, ge=0)
    notes: Optional[str] = None


class ShipmentCreate(ShipmentBase):
    pass


class ShipmentUpdate(BaseModel):
    carrier: Optional[str] = None
    tracking_number: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None
    dispatch_date: Optional[date] = None
    expected_delivery_date: Optional[date] = None
    actual_delivery_date: Optional[date] = None
    status: Optional[str] = None
    customs_status: Optional[str] = None
    customs_milestone: Optional[str] = None
    delivery_exception: Optional[str] = None
    package_count: Optional[int] = Field(None, ge=1)
    weight_kg: Optional[float] = Field(None, ge=0)
    notes: Optional[str] = None


class ShipmentOut(ShipmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shipment_number: str
    created_at: datetime
    updated_at: datetime
    project_name: Optional[str] = None
    customer_name: Optional[str] = None
    facility_name: Optional[str] = None
