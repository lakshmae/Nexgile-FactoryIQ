from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import TimestampMixin


class Customer(TimestampMixin, Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    contact_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    country: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Active", nullable=False)

    users: Mapped[list["User"]] = relationship("User", back_populates="customer")
    projects: Mapped[list["Project"]] = relationship("Project", back_populates="customer")


class Facility(TimestampMixin, Base):
    __tablename__ = "facilities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country: Mapped[str | None] = mapped_column(String(80), nullable=True)
    manager_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    capacity_units_per_day: Mapped[float] = mapped_column(Float, default=1000.0, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="Operational", nullable=False)

    users: Mapped[list["User"]] = relationship("User", back_populates="facility")
    projects: Mapped[list["Project"]] = relationship("Project", back_populates="facility")
    production_lines: Mapped[list["ProductionLine"]] = relationship("ProductionLine", back_populates="facility")
