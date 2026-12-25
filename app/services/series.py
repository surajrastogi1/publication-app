import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.series import DistributorSeries, Series
from app.repositories import distributor as distributor_repo
from app.repositories import publication as publication_repo
from app.repositories import series as repo
from app.schemas.series import SeriesCreate, SeriesUpdate


def create_series(db: Session, payload: SeriesCreate) -> Series:
    if not publication_repo.get_by_id(db, payload.publication_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Publication not found",
        )
    if repo.get_by_publication_and_name(db, payload.publication_id, payload.name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Series '{payload.name}' already exists for this publication",
        )
    return repo.create(db, payload)


def get_series(db: Session, series_id: uuid.UUID) -> Series:
    series = repo.get_by_id(db, series_id)
    if not series:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Series not found",
        )
    return series


def list_series(
    db: Session,
    *,
    publication_id: uuid.UUID | None = None,
    include_inactive: bool = False,
    search: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Series]:
    return repo.list_all(
        db,
        publication_id=publication_id,
        include_inactive=include_inactive,
        search=search,
        skip=skip,
        limit=limit,
    )


def update_series(
    db: Session, series_id: uuid.UUID, payload: SeriesUpdate
) -> Series:
    series = get_series(db, series_id)
    if payload.name and payload.name.strip().lower() != series.name.lower():
        existing = repo.get_by_publication_and_name(
            db, series.publication_id, payload.name
        )
        if existing and existing.id != series.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Series '{payload.name}' already exists for this publication",
            )
    return repo.update(db, series, payload)


def deactivate_series(db: Session, series_id: uuid.UUID) -> Series:
    series = get_series(db, series_id)
    return repo.soft_delete(db, series)


# --- Distributor-Series Mappings ---

def assign_distributor_to_series(
    db: Session, distributor_id: uuid.UUID, series_id: uuid.UUID
) -> DistributorSeries:
    if not distributor_repo.get_by_id(db, distributor_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Distributor not found",
        )
    get_series(db, series_id)

    existing = repo.get_link(db, distributor_id, series_id)
    if existing:
        if existing.is_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Distributor is already mapped to this series",
            )
        return repo.reactivate_link(db, existing)

    return repo.create_link(db, distributor_id, series_id)


def unassign_distributor_from_series(
    db: Session, distributor_id: uuid.UUID, series_id: uuid.UUID
) -> DistributorSeries:
    link = repo.get_link(db, distributor_id, series_id)
    if not link or not link.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active distributor-series mapping not found",
        )
    return repo.deactivate_link(db, link)


def list_series_for_distributor(
    db: Session, distributor_id: uuid.UUID, *, include_inactive: bool = False
) -> list[DistributorSeries]:
    if not distributor_repo.get_by_id(db, distributor_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Distributor not found",
        )
    return repo.list_links_for_distributor(
        db, distributor_id, include_inactive=include_inactive
    )


def list_distributors_for_series(
    db: Session, series_id: uuid.UUID, *, include_inactive: bool = False
) -> list[DistributorSeries]:
    get_series(db, series_id)
    return repo.list_links_for_series(
        db, series_id, include_inactive=include_inactive
    )