from datetime import date, datetime
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import TimestampMixin


class Inspection(TimestampMixin, Base):
    __tablename__ = "inspections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inspection_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    work_order_id: Mapped[int | None] = mapped_column(ForeignKey("work_orders.id"), nullable=True, index=True)
    production_line_id: Mapped[int | None] = mapped_column(ForeignKey("production_lines.id"), nullable=True)
    inspection_type: Mapped[str] = mapped_column(String(50), default="In-Line", nullable=False, index=True)
    station: Mapped[str | None] = mapped_column(String(100), nullable=True)
    inspected_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    passed_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    result: Mapped[str] = mapped_column(String(30), default="Pass", nullable=False, index=True)
    inspector_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    evidence_file_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    inspection_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    project: Mapped["Project"] = relationship("Project")
    work_order: Mapped["WorkOrder | None"] = relationship("WorkOrder")
    production_line: Mapped["ProductionLine | None"] = relationship("ProductionLine")
    inspector: Mapped["User | None"] = relationship("User", foreign_keys=[inspector_id])


class Defect(TimestampMixin, Base):
    __tablename__ = "defects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    defect_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True, index=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_orders.id"), nullable=False, index=True)
    inspection_id: Mapped[int | None] = mapped_column(ForeignKey("inspections.id"), nullable=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(30), default="Medium", nullable=False, index=True)
    station: Mapped[str | None] = mapped_column(String(100), nullable=True)
    date_reported: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    assigned_engineer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    resolution_status: Mapped[str] = mapped_column(String(40), default="Open", nullable=False, index=True)
    quantity_affected: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    project: Mapped["Project | None"] = relationship("Project")
    work_order: Mapped["WorkOrder"] = relationship("WorkOrder")
    inspection: Mapped["Inspection | None"] = relationship("Inspection")
    assigned_engineer: Mapped["User | None"] = relationship("User", foreign_keys=[assigned_engineer_id])


class NCRRecord(TimestampMixin, Base):
    __tablename__ = "ncr_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    ncr_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True, index=True)
    work_order_id: Mapped[int | None] = mapped_column(ForeignKey("work_orders.id"), nullable=True, index=True)
    defect_id: Mapped[int | None] = mapped_column(ForeignKey("defects.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    defect_details: Mapped[str] = mapped_column(Text, nullable=False)
    affected_product: Mapped[str | None] = mapped_column(String(140), nullable=True)
    affected_quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    containment_actions: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    responsible_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Open", nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(30), default="Major", nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project | None"] = relationship("Project")
    work_order: Mapped["WorkOrder | None"] = relationship("WorkOrder")
    defect: Mapped["Defect | None"] = relationship("Defect")
    responsible_user: Mapped["User | None"] = relationship("User", foreign_keys=[responsible_user_id])


class CAPARecord(TimestampMixin, Base):
    __tablename__ = "capa_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    capa_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    ncr_id: Mapped[int | None] = mapped_column(ForeignKey("ncr_records.id"), nullable=True, index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    root_cause_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    five_why_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    fishbone_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrective_actions: Mapped[str | None] = mapped_column(Text, nullable=True)
    preventive_actions: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="Pending", nullable=False)
    effectiveness_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Open", nullable=False, index=True)

    ncr: Mapped["NCRRecord | None"] = relationship("NCRRecord")
    project: Mapped["Project | None"] = relationship("Project")
    owner: Mapped["User | None"] = relationship("User", foreign_keys=[owner_id])


class Certification(TimestampMixin, Base):
    __tablename__ = "certifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    certification_number: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(40), default="ISO", nullable=False, index=True)
    issuing_organization: Mapped[str] = mapped_column(String(160), nullable=False)
    facility_id: Mapped[int | None] = mapped_column(ForeignKey("facilities.id"), nullable=True)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    renewal_status: Mapped[str] = mapped_column(String(40), default="Active", nullable=False, index=True)
    certificate_file_path: Mapped[str | None] = mapped_column(String(300), nullable=True)

    facility: Mapped["Facility | None"] = relationship("Facility")


class Audit(TimestampMixin, Base):
    __tablename__ = "audits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    audit_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    audit_type: Mapped[str] = mapped_column(String(40), default="Internal", nullable=False)
    facility_id: Mapped[int | None] = mapped_column(ForeignKey("facilities.id"), nullable=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True)
    auditor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    completed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    checklist_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    findings: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrective_actions: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Scheduled", nullable=False, index=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)

    facility: Mapped["Facility | None"] = relationship("Facility")
    project: Mapped["Project | None"] = relationship("Project")
    auditor: Mapped["User | None"] = relationship("User", foreign_keys=[auditor_id])
