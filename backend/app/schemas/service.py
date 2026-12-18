from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class RMABase(BaseModel):
    rma_number: Optional[str] = None
    customer_id: Optional[int] = None
    project_id: Optional[int] = None
    product_name: str = Field(..., min_length=2, max_length=160)
    serial_number: Optional[str] = None
    issue_reason: str = Field(..., min_length=2, max_length=120)
    issue_description: str = Field(..., min_length=2)
    supporting_image_path: Optional[str] = None
    status: str = "Submitted"
    return_tracking_number: Optional[str] = None
    assigned_engineer_id: Optional[int] = None
    review_notes: Optional[str] = None


class RMACreate(RMABase):
    pass


class RMAUpdate(BaseModel):
    status: Optional[str] = None
    return_tracking_number: Optional[str] = None
    assigned_engineer_id: Optional[int] = None
    review_notes: Optional[str] = None


class RMAOut(RMABase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rma_number: str
    customer_id: int
    reviewed_by_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    customer_name: Optional[str] = None
    assigned_engineer_name: Optional[str] = None


class RepairCaseBase(BaseModel):
    case_number: Optional[str] = None
    rma_id: Optional[int] = None
    customer_id: Optional[int] = None
    technician_id: Optional[int] = None
    product_name: str = Field(..., min_length=2, max_length=160)
    serial_number: Optional[str] = None
    diagnosis: Optional[str] = None
    repair_cost: float = Field(0.0, ge=0)
    quotation_amount: float = Field(0.0, ge=0)
    customer_approval_status: str = "Pending"
    repair_activities: Optional[str] = None
    final_test_result: str = "Pending"
    outbound_tracking_number: Optional[str] = None
    status: str = "Open"


class RepairCaseCreate(RepairCaseBase):
    pass


class RepairCaseUpdate(BaseModel):
    technician_id: Optional[int] = None
    diagnosis: Optional[str] = None
    repair_cost: Optional[float] = Field(None, ge=0)
    quotation_amount: Optional[float] = Field(None, ge=0)
    customer_approval_status: Optional[str] = None
    repair_activities: Optional[str] = None
    final_test_result: Optional[str] = None
    outbound_tracking_number: Optional[str] = None
    status: Optional[str] = None


class RepairCaseOut(RepairCaseBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_number: str
    created_at: datetime
    updated_at: datetime
    customer_name: Optional[str] = None
    technician_name: Optional[str] = None
    rma_number: Optional[str] = None


class WarrantyClaimBase(BaseModel):
    claim_number: Optional[str] = None
    customer_id: Optional[int] = None
    project_id: Optional[int] = None
    product_name: str = Field(..., min_length=2, max_length=160)
    serial_number: str = Field(..., min_length=2, max_length=100)
    warranty_start_date: date
    warranty_end_date: date
    claim_date: date
    issue_description: str = Field(..., min_length=2)
    claim_amount: float = Field(0.0, ge=0)
    status: str = "Submitted"
    resolution_notes: Optional[str] = None


class WarrantyClaimCreate(WarrantyClaimBase):
    pass


class WarrantyClaimUpdate(BaseModel):
    status: Optional[str] = None
    claim_amount: Optional[float] = Field(None, ge=0)
    resolution_notes: Optional[str] = None


class WarrantyClaimOut(WarrantyClaimBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_number: str
    customer_id: int
    reviewed_by_id: Optional[int] = None
    is_within_warranty: bool = True
    created_at: datetime
    updated_at: datetime
    customer_name: Optional[str] = None


class SparePartBase(BaseModel):
    part_number: str = Field(..., min_length=2, max_length=60)
    name: str = Field(..., min_length=2, max_length=160)
    category: str = "Mechanical"
    compatible_products: Optional[str] = None
    stock_quantity: int = Field(0, ge=0)
    minimum_stock: int = Field(10, ge=0)
    unit_price: float = Field(0.0, ge=0)
    warehouse_location: Optional[str] = None
    lead_time_days: int = Field(7, ge=0)


class SparePartCreate(SparePartBase):
    pass


class SparePartUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    compatible_products: Optional[str] = None
    stock_quantity: Optional[int] = Field(None, ge=0)
    minimum_stock: Optional[int] = Field(None, ge=0)
    unit_price: Optional[float] = Field(None, ge=0)
    warehouse_location: Optional[str] = None
    lead_time_days: Optional[int] = Field(None, ge=0)


class SparePartOut(SparePartBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_low_stock: bool = False
    created_at: datetime
    updated_at: datetime


class SparePartOrderCreate(BaseModel):
    spare_part_id: int
    repair_case_id: Optional[int] = None
    customer_id: Optional[int] = None
    quantity: int = Field(..., ge=1)
    expected_delivery_date: Optional[date] = None


class SparePartOrderUpdate(BaseModel):
    status: Optional[str] = None
    expected_delivery_date: Optional[date] = None


class SparePartOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_number: str
    spare_part_id: int
    repair_case_id: Optional[int] = None
    customer_id: Optional[int] = None
    quantity: int
    total_price: float
    status: str
    expected_delivery_date: Optional[date] = None
    created_at: datetime
    part_name: Optional[str] = None
    part_number: Optional[str] = None
