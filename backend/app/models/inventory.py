from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import TimestampMixin


class InventoryItem(TimestampMixin, Base):
    __tablename__ = "inventory_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sku: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), default="Raw Material", nullable=False, index=True)
    unit_of_measure: Mapped[str] = mapped_column(String(30), default="pcs", nullable=False)
    facility_id: Mapped[int | None] = mapped_column(ForeignKey("facilities.id"), nullable=True, index=True)
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    warehouse_location: Mapped[str | None] = mapped_column(String(100), nullable=True)
    total_stock: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    allocated_stock: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    minimum_stock: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    maximum_stock: Mapped[float] = mapped_column(Float, default=1000.0, nullable=False)
    unit_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    facility: Mapped["Facility | None"] = relationship("Facility")
    supplier: Mapped["Supplier | None"] = relationship("Supplier")
    transactions: Mapped[list["InventoryTransaction"]] = relationship(
        "InventoryTransaction", back_populates="inventory_item", cascade="all, delete-orphan"
    )

    @property
    def available_stock(self) -> float:
        return max(0.0, round(self.total_stock - self.allocated_stock, 2))

    @property
    def low_stock_alert(self) -> bool:
        return self.available_stock <= self.minimum_stock


class InventoryTransaction(TimestampMixin, Base):
    __tablename__ = "inventory_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inventory_item_id: Mapped[int] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    transaction_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    previous_stock: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    new_stock: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reference_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reference_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    work_order_id: Mapped[int | None] = mapped_column(ForeignKey("work_orders.id"), nullable=True)
    from_location: Mapped[str | None] = mapped_column(String(100), nullable=True)
    to_location: Mapped[str | None] = mapped_column(String(100), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    performed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    inventory_item: Mapped["InventoryItem"] = relationship("InventoryItem", back_populates="transactions")
    work_order: Mapped["WorkOrder | None"] = relationship("WorkOrder")
    performed_by: Mapped["User | None"] = relationship("User")


class Forecast(TimestampMixin, Base):
    __tablename__ = "forecasts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True, index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), nullable=True, index=True)
    inventory_item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id"), nullable=False, index=True)
    forecast_period: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    expected_demand: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    project: Mapped["Project | None"] = relationship("Project")
    customer: Mapped["Customer | None"] = relationship("Customer")
    inventory_item: Mapped["InventoryItem"] = relationship("InventoryItem")
