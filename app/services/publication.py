import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.publication import Publication
from app.repositories import publication as repo
from app.schemas.publication import PublicationCreate, PublicationUpdate


def create_publication(db: Session, payload: PublicationCreate) -> Publication:
    if repo.get_by_name(db, payload.name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Publication '{payload.name}' already exists",
        )
    return repo.create(db, payload)


def get_publication(db: Session, publication_id: uuid.UUID) -> Publication:
    publication = repo.get_by_id(db, publication_id)
    if not publication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Publication not found",
        )
    return publication


def list_publications(
    db: Session,
    *,
    include_inactive: bool = False,
    search: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Publication]:
    return repo.list_all(
        db,
        include_inactive=include_inactive,
        search=search,
        skip=skip,
        limit=limit,
    )


def update_publication(
    db: Session, publication_id: uuid.UUID, payload: PublicationUpdate
) -> Publication:
    publication = get_publication(db, publication_id)
    if payload.name and payload.name.strip().lower() != publication.name.lower():
        existing = repo.get_by_name(db, payload.name)
        if existing and existing.id != publication.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Publication '{payload.name}' already exists",
            )
    return repo.update(db, publication, payload)


def deactivate_publication(db: Session, publication_id: uuid.UUID) -> Publication:
    publication = get_publication(db, publication_id)
    return repo.soft_delete(db, publication)