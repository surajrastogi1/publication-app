import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.publication import (
    PublicationCreate,
    PublicationResponse,
    PublicationUpdate,
)
from app.services import publication as service

router = APIRouter(
    prefix="/api/v1/publications",
    tags=["Publications"],
    dependencies=[Depends(get_current_user)],
)


@router.post("", response_model=PublicationResponse, status_code=status.HTTP_201_CREATED)
def create_publication(payload: PublicationCreate, db: Session = Depends(get_db)):
    return service.create_publication(db, payload)


@router.get("", response_model=list[PublicationResponse])
def list_publications(
    search: str | None = Query(None, description="Filter by publication name"),
    include_inactive: bool = Query(False),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return service.list_publications(
        db,
        include_inactive=include_inactive,
        search=search,
        skip=skip,
        limit=limit,
    )


@router.get("/{publication_id}", response_model=PublicationResponse)
def get_publication(publication_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.get_publication(db, publication_id)


@router.patch("/{publication_id}", response_model=PublicationResponse)
def update_publication(
    publication_id: uuid.UUID,
    payload: PublicationUpdate,
    db: Session = Depends(get_db),
):
    return service.update_publication(db, publication_id, payload)


@router.delete("/{publication_id}", response_model=PublicationResponse)
def deactivate_publication(
    publication_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    return service.deactivate_publication(db, publication_id)