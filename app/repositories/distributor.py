import uuid
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.models.distributor import Distributor
from app.schemas.distributor import DistributorCreate, DistributorUpdate


def get_by_id(db: Session, distributor_id: uuid.UUID) -> Distributor | None:
    return db.get(Distributor, distributor_id)


def list_all(
    db: Session,
    *,
    include_inactive: bool = False,
    search: str | None = None,
    city: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Distributor]:
    stmt = select(Distributor)
    if not include_inactive:
        stmt = stmt.where(Distributor.is_active.is_(True))
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Distributor.name.ilike(pattern),
                Distributor.business_name.ilike(pattern),
                Distributor.phone.ilike(pattern),
            )
        )
    if city:
        stmt = stmt.where(Distributor.city.ilike(f"%{city.strip()}%"))
    stmt = stmt.order_by(Distributor.name.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def create(db: Session, payload: DistributorCreate) -> Distributor:
    distributor = Distributor(**payload.model_dump())
    db.add(distributor)
    db.commit()
    db.refresh(distributor)
    return distributor


def update(
    db: Session, distributor: Distributor, payload: DistributorUpdate
) -> Distributor:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(distributor, field, value)
    db.commit()
    db.refresh(distributor)
    return distributor


def soft_delete(db: Session, distributor: Distributor) -> Distributor:
    distributor.is_active = False
    db.commit()
    db.refresh(distributor)
    return distributor