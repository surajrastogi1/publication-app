import uuid
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models.publication import Publication
from app.schemas.publication import PublicationCreate, PublicationUpdate


def get_by_id(db: Session, publication_id: uuid.UUID) -> Publication | None:
    return db.get(Publication, publication_id)


def get_by_name(db: Session, name: str) -> Publication | None:
    stmt = select(Publication).where(func.lower(Publication.name) == name.strip().lower())
    return db.scalar(stmt)


def list_all(
    db: Session,
    *,
    include_inactive: bool = False,
    search: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Publication]:
    stmt = select(Publication)
    if not include_inactive:
        stmt = stmt.where(Publication.is_active.is_(True))
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Publication.name.ilike(pattern))
    stmt = stmt.order_by(Publication.name.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def create(db: Session, payload: PublicationCreate) -> Publication:
    publication = Publication(**payload.model_dump())
    db.add(publication)
    db.commit()
    db.refresh(publication)
    return publication


def update(
    db: Session, publication: Publication, payload: PublicationUpdate
) -> Publication:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(publication, field, value)
    db.commit()
    db.refresh(publication)
    return publication


def soft_delete(db: Session, publication: Publication) -> Publication:
    publication.is_active = False
    db.commit()
    db.refresh(publication)
    return publication