import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.series import (
    DistributorSeriesCreate,
    DistributorSeriesResponse,
    SeriesCreate,
    SeriesResponse,
    SeriesUpdate,
)
from app.services import series as service

router = APIRouter(
    prefix="/api/v1/series",
    tags=["Series"],
    dependencies=[Depends(get_current_user)],
)


@router.post("", response_model=SeriesResponse, status_code=status.HTTP_201_CREATED)
def create_series(payload: SeriesCreate, db: Session = Depends(get_db)):
    return service.create_series(db, payload)


@router.get("", response_model=list[SeriesResponse])
def list_series(
    publication_id: uuid.UUID | None = Query(None),
    search: str | None = Query(None),
    include_inactive: bool = Query(False),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return service.list_series(
        db,
        publication_id=publication_id,
        include_inactive=include_inactive,
        search=search,
        skip=skip,
        limit=limit,
    )


@router.get("/{series_id}", response_model=SeriesResponse)
def get_series(series_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.get_series(db, series_id)


@router.patch("/{series_id}", response_model=SeriesResponse)
def update_series(
    series_id: uuid.UUID,
    payload: SeriesUpdate,
    db: Session = Depends(get_db),
):
    return service.update_series(db, series_id, payload)


@router.delete("/{series_id}", response_model=SeriesResponse)
def deactivate_series(series_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.deactivate_series(db, series_id)


# --- Distributor-Series Mappings ---

@router.post(
    "/assignments",
    response_model=DistributorSeriesResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_distributor(
    payload: DistributorSeriesCreate, db: Session = Depends(get_db)
):
    return service.assign_distributor_to_series(
        db, payload.distributor_id, payload.series_id
    )


@router.delete(
    "/{series_id}/distributors/{distributor_id}",
    response_model=DistributorSeriesResponse,
)
def unassign_distributor(
    series_id: uuid.UUID,
    distributor_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    return service.unassign_distributor_from_series(db, distributor_id, series_id)


@router.get(
    "/{series_id}/distributors",
    response_model=list[DistributorSeriesResponse],
)
def get_series_distributors(
    series_id: uuid.UUID,
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
):
    return service.list_distributors_for_series(
        db, series_id, include_inactive=include_inactive
    )


@router.get(
    "/by-distributor/{distributor_id}",
    response_model=list[DistributorSeriesResponse],
)
def get_distributor_series(
    distributor_id: uuid.UUID,
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
):
    return service.list_series_for_distributor(
        db, distributor_id, include_inactive=include_inactive
    )