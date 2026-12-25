import uuid
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models.series import DistributorSeries, Series
from app.schemas.series import SeriesCreate, SeriesUpdate


# --- Series ---

def get_by_id(db: Session, series_id: uuid.UUID) -> Series | None:
    return db.get(Series, series_id)


def get_by_publication_and_name(
    db: Session, publication_id: uuid.UUID, name: str
) -> Series | None:
    stmt = select(Series).where(
        Series.publication_id == publication_id,
        func.lower(Series.name) == name.strip().lower(),
    )
    return db.scalar(stmt)


def list_all(
    db: Session,
    *,
    publication_id: uuid.UUID | None = None,
    include_inactive: bool = False,
    search: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Series]:
    stmt = select(Series)
    if publication_id:
        stmt = stmt.where(Series.publication_id == publication_id)
    if not include_inactive:
        stmt = stmt.where(Series.is_active.is_(True))
    if search:
        stmt = stmt.where(Series.name.ilike(f"%{search.strip()}%"))
    stmt = stmt.order_by(Series.name.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def create(db: Session, payload: SeriesCreate) -> Series:
    series = Series(**payload.model_dump())
    db.add(series)
    db.commit()
    db.refresh(series)
    return series


def update(db: Session, series: Series, payload: SeriesUpdate) -> Series:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(series, field, value)
    db.commit()
    db.refresh(series)
    return series


def soft_delete(db: Session, series: Series) -> Series:
    series.is_active = False
    db.commit()
    db.refresh(series)
    return series


# --- Distributor-Series Mappings ---

def get_link(
    db: Session, distributor_id: uuid.UUID, series_id: uuid.UUID
) -> DistributorSeries | None:
    stmt = select(DistributorSeries).where(
        DistributorSeries.distributor_id == distributor_id,
        DistributorSeries.series_id == series_id,
    )
    return db.scalar(stmt)


def create_link(
    db: Session, distributor_id: uuid.UUID, series_id: uuid.UUID
) -> DistributorSeries:
    link = DistributorSeries(distributor_id=distributor_id, series_id=series_id)
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


def reactivate_link(db: Session, link: DistributorSeries) -> DistributorSeries:
    link.is_active = True
    db.commit()
    db.refresh(link)
    return link


def deactivate_link(db: Session, link: DistributorSeries) -> DistributorSeries:
    link.is_active = False
    db.commit()
    db.refresh(link)
    return link


def list_links_for_distributor(
    db: Session, distributor_id: uuid.UUID, *, include_inactive: bool = False
) -> list[DistributorSeries]:
    stmt = select(DistributorSeries).where(
        DistributorSeries.distributor_id == distributor_id
    )
    if not include_inactive:
        stmt = stmt.where(DistributorSeries.is_active.is_(True))
    return list(db.scalars(stmt).all())


def list_links_for_series(
    db: Session, series_id: uuid.UUID, *, include_inactive: bool = False
) -> list[DistributorSeries]:
    stmt = select(DistributorSeries).where(DistributorSeries.series_id == series_id)
    if not include_inactive:
        stmt = stmt.where(DistributorSeries.is_active.is_(True))
    return list(db.scalars(stmt).all())