from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UUIDMixin


class Publication(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "publications"

    name: Mapped[str] = mapped_column(String(200), unique=True, index=True, nullable=False)
    contact_person: Mapped[str | None] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(255))
    gstin: Mapped[str | None] = mapped_column(String(20))
    address: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    series: Mapped[list["Series"]] = relationship(back_populates="publication")
    purchase_invoices: Mapped[list["PurchaseInvoice"]] = relationship(back_populates="publication")