from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ProductionLineBase(BaseModel):
    line_code: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=2, max_length=120)
    facility_id: int
    hourly_capacity: float = Field(100.0, ge=0)
    daily_capacity: float = Field(1600.0, ge=0)
    status: str = "Active"
    supervisor_name: Optional[str] = None


class ProductionLineCreate(ProductionLineBase):
    pass


class ProductionLineUpdate(BaseModel):
    name: Optional[str] = None
    facility_id: Optional[int] = None
    hourly_capacity: Optional[float] = Field(None, ge=0)
    daily_capacity: Optional[float] = Field(None, ge=0)
    status: Optional[str] = None
    supervisor_name: Optional[str] = None


class ProductionLineOut(ProductionLineBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    facility_name: Optional[str] = None
    utilization_pct: float = 0.0


class WorkOrderBase(BaseModel):
    work_order_number: str = Field(..., min_length=2, max_length=50)
    project_id: int
    facility_id: Optional[int] = None
    production_line_id: Optional[int] = None
    product_name: str = Field(..., min_length=2, max_length=160)
    part_number: Optional[str] = None
    target_quantity: int = Field(..., ge=0)
    completed_quantity: int = Field(0, ge=0)
    stage: str = "Queued"
    status: str = "Planned"
    cycle_time_minutes: float = Field(0.0, ge=0)
    bottleneck_notes: Optional[str] = None
    planned_start: Optional[date] = None
    planned_end: Optional[date] = None
    actual_start: Optional[date] = None
    actual_end: Optional[date] = None
    assigned_operator_id: Optional[int] = None


class WorkOrderCreate(WorkOrderBase):
    pass


class WorkOrderUpdate(BaseModel):
    facility_id: Optional[int] = None
    production_line_id: Optional[int] = None
    product_name: Optional[str] = None
    part_number: Optional[str] = None
    target_quantity: Optional[int] = Field(None, ge=0)
    completed_quantity: Optional[int] = Field(None, ge=0)
    stage: Optional[str] = None
    status: Optional[str] = None
    cycle_time_minutes: Optional[float] = Field(None, ge=0)
    bottleneck_notes: Optional[str] = None
    planned_start: Optional[date] = None
    planned_end: Optional[date] = None
    actual_start: Optional[date] = None
    actual_end: Optional[date] = None
    assigned_operator_id: Optional[int] = None


class WorkOrderOut(WorkOrderBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    project_name: Optional[str] = None
    facility_name: Optional[str] = None
    line_name: Optional[str] = None
    progress_pct: float = 0.0


class ProductionRecordBase(BaseModel):
    project_id: int
    work_order_id: int
    facility_id: Optional[int] = None
    production_line_id: Optional[int] = None
    shift: str = "Shift A"
    production_date: date
    planned_quantity: int = Field(..., ge=0)
    actual_quantity: int = Field(..., ge=0)
    wip_quantity: int = Field(0, ge=0)
    good_units: Optional[int] = Field(None, ge=0)
    defective_quantity: int = Field(0, ge=0)
    rework_quantity: int = Field(0, ge=0)
    operator_id: Optional[int] = None
    notes: Optional[str] = None


class ProductionRecordCreate(ProductionRecordBase):
    pass


class ProductionRecordUpdate(BaseModel):
    shift: Optional[str] = None
    production_date: Optional[date] = None
    planned_quantity: Optional[int] = Field(None, ge=0)
    actual_quantity: Optional[int] = Field(None, ge=0)
    wip_quantity: Optional[int] = Field(None, ge=0)
    good_units: Optional[int] = Field(None, ge=0)
    defective_quantity: Optional[int] = Field(None, ge=0)
    rework_quantity: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = None


class ProductionRecordOut(ProductionRecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    good_units: int
    created_at: datetime
    updated_at: datetime
    project_name: Optional[str] = None
    work_order_number: Optional[str] = None
    facility_name: Optional[str] = None
    line_name: Optional[str] = None
    achievement_pct: float = 0.0
    defect_rate_pct: float = 0.0
    yield_pct: float = 0.0
