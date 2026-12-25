import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.distributor import Distributor
from app.repositories import distributor as repo
from app.schemas.distributor import DistributorCreate, DistributorUpdate


def create_distributor(db: Session, payload: DistributorCreate) -> Distributor:
    return repo.create(db, payload)


def get_distributor(db: Session, distributor_id: uuid.UUID) -> Distributor:
    distributor = repo.get_by_id(db, distributor_id)
    if not distributor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Distributor not found",
        )
    return distributor


def list_distributors(
    db: Session,
    *,
    include_inactive: bool = False,
    search: str | None = None,
    city: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Distributor]:
    return repo.list_all(
        db,
        include_inactive=include_inactive,
        search=search,
        city=city,
        skip=skip,
        limit=limit,
    )


def update_distributor(
    db: Session, distributor_id: uuid.UUID, payload: DistributorUpdate
) -> Distributor:
    distributor = get_distributor(db, distributor_id)
    return repo.update(db, distributor, payload)


def deactivate_distributor(db: Session, distributor_id: uuid.UUID) -> Distributor:
    distributor = get_distributor(db, distributor_id)
    return repo.soft_delete(db, distributor)