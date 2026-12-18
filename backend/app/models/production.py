from datetime import date
from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import TimestampMixin


class ProductionLine(TimestampMixin, Base):
    __tablename__ = "production_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    line_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    facility_id: Mapped[int] = mapped_column(ForeignKey("facilities.id"), nullable=False, index=True)
    hourly_capacity: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    daily_capacity: Mapped[float] = mapped_column(Float, default=1600.0, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="Active", nullable=False)
    supervisor_name: Mapped[str | None] = mapped_column(String(120), nullable=True)

    facility: Mapped["Facility"] = relationship("Facility", back_populates="production_lines")
    work_orders: Mapped[list["WorkOrder"]] = relationship("WorkOrder", back_populates="production_line")


class WorkOrder(TimestampMixin, Base):
    __tablename__ = "work_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    work_order_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    facility_id: Mapped[int | None] = mapped_column(ForeignKey("facilities.id"), nullable=True, index=True)
    production_line_id: Mapped[int | None] = mapped_column(ForeignKey("production_lines.id"), nullable=True, index=True)
    product_name: Mapped[str] = mapped_column(String(160), nullable=False)
    part_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    target_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stage: Mapped[str] = mapped_column(String(50), default="Queued", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="Planned", nullable=False, index=True)
    cycle_time_minutes: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    bottleneck_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    planned_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    planned_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    actual_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    actual_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    assigned_operator_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    project: Mapped["Project"] = relationship("Project", back_populates="work_orders")
    facility: Mapped["Facility | None"] = relationship("Facility")
    production_line: Mapped["ProductionLine | None"] = relationship("ProductionLine", back_populates="work_orders")
    assigned_operator: Mapped["User | None"] = relationship("User", foreign_keys=[assigned_operator_id])
    production_records: Mapped[list["ProductionRecord"]] = relationship(
        "ProductionRecord", back_populates="work_order", cascade="all, delete-orphan"
    )


class ProductionRecord(TimestampMixin, Base):
    __tablename__ = "production_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    work_order_id: Mapped[int] = mapped_column(ForeignKey("work_orders.id"), nullable=False, index=True)
    facility_id: Mapped[int | None] = mapped_column(ForeignKey("facilities.id"), nullable=True, index=True)
    production_line_id: Mapped[int | None] = mapped_column(ForeignKey("production_lines.id"), nullable=True, index=True)
    shift: Mapped[str] = mapped_column(String(30), default="Shift A", nullable=False, index=True)
    production_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    planned_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    actual_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    wip_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    good_units: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    defective_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rework_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    operator_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship("Project")
    work_order: Mapped["WorkOrder"] = relationship("WorkOrder", back_populates="production_records")
    facility: Mapped["Facility | None"] = relationship("Facility")
    production_line: Mapped["ProductionLine | None"] = relationship("ProductionLine")
    operator: Mapped["User | None"] = relationship("User", foreign_keys=[operator_id])
