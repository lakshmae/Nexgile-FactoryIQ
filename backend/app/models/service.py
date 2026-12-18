from datetime import date
from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import TimestampMixin


class RMARequest(TimestampMixin, Base):
    __tablename__ = "rma_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    rma_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True, index=True)
    product_name: Mapped[str] = mapped_column(String(160), nullable=False)
    serial_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    issue_reason: Mapped[str] = mapped_column(String(120), nullable=False)
    issue_description: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_image_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Submitted", nullable=False, index=True)
    return_tracking_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    assigned_engineer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    customer: Mapped["Customer"] = relationship("Customer")
    project: Mapped["Project | None"] = relationship("Project")
    assigned_engineer: Mapped["User | None"] = relationship("User", foreign_keys=[assigned_engineer_id])
    reviewed_by: Mapped["User | None"] = relationship("User", foreign_keys=[reviewed_by_id])
    repair_cases: Mapped[list["RepairCase"]] = relationship("RepairCase", back_populates="rma")


class RepairCase(TimestampMixin, Base):
    __tablename__ = "repair_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    case_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    rma_id: Mapped[int | None] = mapped_column(ForeignKey("rma_requests.id"), nullable=True, index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), nullable=True, index=True)
    technician_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    product_name: Mapped[str] = mapped_column(String(160), nullable=False)
    serial_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    diagnosis: Mapped[str | None] = mapped_column(Text, nullable=True)
    repair_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    quotation_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    customer_approval_status: Mapped[str] = mapped_column(String(40), default="Pending", nullable=False)
    repair_activities: Mapped[str | None] = mapped_column(Text, nullable=True)
    final_test_result: Mapped[str] = mapped_column(String(40), default="Pending", nullable=False)
    outbound_tracking_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Open", nullable=False, index=True)

    rma: Mapped["RMARequest | None"] = relationship("RMARequest", back_populates="repair_cases")
    customer: Mapped["Customer | None"] = relationship("Customer")
    technician: Mapped["User | None"] = relationship("User", foreign_keys=[technician_id])


class WarrantyClaim(TimestampMixin, Base):
    __tablename__ = "warranty_claims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    claim_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True, index=True)
    product_name: Mapped[str] = mapped_column(String(160), nullable=False)
    serial_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    warranty_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    warranty_end_date: Mapped[date] = mapped_column(Date, nullable=False)
    claim_date: Mapped[date] = mapped_column(Date, nullable=False)
    issue_description: Mapped[str] = mapped_column(Text, nullable=False)
    claim_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="Submitted", nullable=False, index=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    customer: Mapped["Customer"] = relationship("Customer")
    project: Mapped["Project | None"] = relationship("Project")
    reviewed_by: Mapped["User | None"] = relationship("User", foreign_keys=[reviewed_by_id])


class SparePart(TimestampMixin, Base):
    __tablename__ = "spare_parts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    part_number: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), default="Mechanical", nullable=False)
    compatible_products: Mapped[str | None] = mapped_column(Text, nullable=True)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    minimum_stock: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    warehouse_location: Mapped[str | None] = mapped_column(String(100), nullable=True)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=7, nullable=False)


class SparePartOrder(TimestampMixin, Base):
    __tablename__ = "spare_part_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    spare_part_id: Mapped[int] = mapped_column(ForeignKey("spare_parts.id"), nullable=False, index=True)
    repair_case_id: Mapped[int | None] = mapped_column(ForeignKey("repair_cases.id"), nullable=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    total_price: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="Pending", nullable=False, index=True)
    ordered_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    expected_delivery_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    spare_part: Mapped["SparePart"] = relationship("SparePart")
    repair_case: Mapped["RepairCase | None"] = relationship("RepairCase")
    customer: Mapped["Customer | None"] = relationship("Customer")
