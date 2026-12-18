from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class InspectionBase(BaseModel):
    inspection_number: Optional[str] = None
    project_id: int
    work_order_id: Optional[int] = None
    production_line_id: Optional[int] = None
    inspection_type: str = "In-Line"
    station: Optional[str] = None
    inspected_quantity: int = Field(..., ge=0)
    passed_quantity: int = Field(..., ge=0)
    failed_quantity: int = Field(0, ge=0)
    result: str = "Pass"
    inspector_id: Optional[int] = None
    evidence_file_path: Optional[str] = None
    notes: Optional[str] = None
    inspection_date: date


class InspectionCreate(InspectionBase):
    pass


class InspectionUpdate(BaseModel):
    inspection_type: Optional[str] = None
    station: Optional[str] = None
    inspected_quantity: Optional[int] = Field(None, ge=0)
    passed_quantity: Optional[int] = Field(None, ge=0)
    failed_quantity: Optional[int] = Field(None, ge=0)
    result: Optional[str] = None
    notes: Optional[str] = None


class InspectionOut(InspectionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    inspection_number: str
    created_at: datetime
    updated_at: datetime
    project_name: Optional[str] = None
    work_order_number: Optional[str] = None
    inspector_name: Optional[str] = None


class DefectBase(BaseModel):
    defect_code: Optional[str] = None
    project_id: Optional[int] = None
    work_order_id: int
    inspection_id: Optional[int] = None
    category: str = Field(..., min_length=2, max_length=80)
    description: str = Field(..., min_length=2)
    severity: str = "Medium"
    station: Optional[str] = None
    date_reported: date
    assigned_engineer_id: Optional[int] = None
    resolution_status: str = "Open"
    quantity_affected: int = Field(1, ge=1)


class DefectCreate(DefectBase):
    pass


class DefectUpdate(BaseModel):
    category: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[str] = None
    station: Optional[str] = None
    assigned_engineer_id: Optional[int] = None
    resolution_status: Optional[str] = None
    quantity_affected: Optional[int] = Field(None, ge=1)


class DefectOut(DefectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    defect_code: str
    created_at: datetime
    updated_at: datetime
    work_order_number: Optional[str] = None
    assigned_engineer_name: Optional[str] = None


class NCRBase(BaseModel):
    ncr_number: Optional[str] = None
    project_id: Optional[int] = None
    work_order_id: Optional[int] = None
    defect_id: Optional[int] = None
    title: str = Field(..., min_length=2, max_length=180)
    defect_details: str = Field(..., min_length=2)
    affected_product: Optional[str] = None
    affected_quantity: int = Field(1, ge=1)
    containment_actions: Optional[str] = None
    photo_path: Optional[str] = None
    responsible_user_id: Optional[int] = None
    status: str = "Open"
    severity: str = "Major"


class NCRCreate(NCRBase):
    pass


class NCRUpdate(BaseModel):
    title: Optional[str] = None
    defect_details: Optional[str] = None
    affected_product: Optional[str] = None
    affected_quantity: Optional[int] = Field(None, ge=1)
    containment_actions: Optional[str] = None
    responsible_user_id: Optional[int] = None
    status: Optional[str] = None
    severity: Optional[str] = None


class NCROut(NCRBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ncr_number: str
    closed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    responsible_user_name: Optional[str] = None


class CAPABase(BaseModel):
    capa_number: Optional[str] = None
    ncr_id: Optional[int] = None
    project_id: Optional[int] = None
    title: str = Field(..., min_length=2, max_length=180)
    root_cause_analysis: Optional[str] = None
    five_why_analysis: Optional[str] = None
    fishbone_analysis: Optional[str] = None
    corrective_actions: Optional[str] = None
    preventive_actions: Optional[str] = None
    owner_id: Optional[int] = None
    due_date: Optional[date] = None
    verification_status: str = "Pending"
    effectiveness_notes: Optional[str] = None
    status: str = "Open"


class CAPACreate(CAPABase):
    pass


class CAPAUpdate(BaseModel):
    title: Optional[str] = None
    root_cause_analysis: Optional[str] = None
    five_why_analysis: Optional[str] = None
    fishbone_analysis: Optional[str] = None
    corrective_actions: Optional[str] = None
    preventive_actions: Optional[str] = None
    owner_id: Optional[int] = None
    due_date: Optional[date] = None
    verification_status: Optional[str] = None
    effectiveness_notes: Optional[str] = None
    status: Optional[str] = None


class CAPAOut(CAPABase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    capa_number: str
    created_at: datetime
    updated_at: datetime
    owner_name: Optional[str] = None


class CertificationBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    certification_number: str = Field(..., min_length=2, max_length=80)
    category: str = "ISO"
    issuing_organization: str = Field(..., min_length=2, max_length=160)
    facility_id: Optional[int] = None
    issue_date: date
    expiry_date: date
    renewal_status: str = "Active"
    certificate_file_path: Optional[str] = None


class CertificationCreate(CertificationBase):
    pass


class CertificationUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    issuing_organization: Optional[str] = None
    facility_id: Optional[int] = None
    issue_date: Optional[date] = None
    expiry_date: Optional[date] = None
    renewal_status: Optional[str] = None
    certificate_file_path: Optional[str] = None


class CertificationOut(CertificationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    facility_name: Optional[str] = None


class AuditBase(BaseModel):
    audit_number: Optional[str] = None
    title: str = Field(..., min_length=2, max_length=180)
    audit_type: str = "Internal"
    facility_id: Optional[int] = None
    project_id: Optional[int] = None
    auditor_id: Optional[int] = None
    scheduled_date: date
    completed_date: Optional[date] = None
    checklist_summary: Optional[str] = None
    findings: Optional[str] = None
    corrective_actions: Optional[str] = None
    status: str = "Scheduled"
    score: Optional[float] = Field(None, ge=0, le=100)


class AuditCreate(AuditBase):
    pass


class AuditUpdate(BaseModel):
    title: Optional[str] = None
    audit_type: Optional[str] = None
    facility_id: Optional[int] = None
    auditor_id: Optional[int] = None
    scheduled_date: Optional[date] = None
    completed_date: Optional[date] = None
    checklist_summary: Optional[str] = None
    findings: Optional[str] = None
    corrective_actions: Optional[str] = None
    status: Optional[str] = None
    score: Optional[float] = Field(None, ge=0, le=100)


class AuditOut(AuditBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    audit_number: str
    created_at: datetime
    updated_at: datetime
    facility_name: Optional[str] = None
    auditor_name: Optional[str] = None
