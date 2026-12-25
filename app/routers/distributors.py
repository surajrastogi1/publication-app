import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.distributor import (
    DistributorCreate,
    DistributorResponse,
    DistributorUpdate,
)
from app.services import distributor as service

router = APIRouter(
    prefix="/api/v1/distributors",
    tags=["Distributors"],
    dependencies=[Depends(get_current_user)],
)


@router.post("", response_model=DistributorResponse, status_code=status.HTTP_201_CREATED)
def create_distributor(payload: DistributorCreate, db: Session = Depends(get_db)):
    return service.create_distributor(db, payload)


@router.get("", response_model=list[DistributorResponse])
def list_distributors(
    search: str | None = Query(None, description="Filter by name, business name, or phone"),
    city: str | None = Query(None, description="Filter by city"),
    include_inactive: bool = Query(False),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return service.list_distributors(
        db,
        include_inactive=include_inactive,
        search=search,
        city=city,
        skip=skip,
        limit=limit,
    )


@router.get("/{distributor_id}", response_model=DistributorResponse)
def get_distributor(distributor_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.get_distributor(db, distributor_id)


@router.patch("/{distributor_id}", response_model=DistributorResponse)
def update_distributor(
    distributor_id: uuid.UUID,
    payload: DistributorUpdate,
    db: Session = Depends(get_db),
):
    return service.update_distributor(db, distributor_id, payload)


@router.delete("/{distributor_id}", response_model=DistributorResponse)
def deactivate_distributor(
    distributor_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    return service.deactivate_distributor(db, distributor_id)