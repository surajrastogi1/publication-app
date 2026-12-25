import uuid
from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UUIDMixin


class Series(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "series"
    __table_args__ = (
        UniqueConstraint("publication_id", "name", name="uq_series_publication_name"),
    )

    publication_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("publications.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    publication: Mapped["Publication"] = relationship(back_populates="series")
    distributor_links: Mapped[list["DistributorSeries"]] = relationship(back_populates="series")


class DistributorSeries(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "distributor_series"
    __table_args__ = (
        UniqueConstraint("distributor_id", "series_id", name="uq_distributor_series"),
    )

    distributor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("distributors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    series_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("series.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    distributor: Mapped["Distributor"] = relationship(back_populates="series_links")
    series: Mapped["Series"] = relationship(back_populates="distributor_links")