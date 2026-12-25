from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UUIDMixin


class Distributor(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "distributors"

    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    business_name: Mapped[str | None] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(255))
    gstin: Mapped[str | None] = mapped_column(String(20))
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(100))
    address: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    series_links: Mapped[list["DistributorSeries"]] = relationship(back_populates="distributor")
    sales_invoices: Mapped[list["SalesInvoice"]] = relationship(back_populates="distributor")