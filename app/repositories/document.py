import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.invoice import Document


def get_by_id(db: Session, document_id: uuid.UUID) -> Document | None:
    return db.get(Document, document_id)


def list_all(
    db: Session,
    *,
    document_type: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Document]:
    stmt = select(Document)
    if document_type:
        stmt = stmt.where(Document.document_type == document_type)
    stmt = stmt.order_by(Document.created_at.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def create(
    db: Session,
    *,
    file_name: str,
    storage_path: str,
    mime_type: str,
    file_size_bytes: int,
    document_type: str,
) -> Document:
    document = Document(
        file_name=file_name,
        storage_path=storage_path,
        mime_type=mime_type,
        file_size_bytes=file_size_bytes,
        document_type=document_type,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def delete(db: Session, document: Document) -> None:
    db.delete(document)
    db.commit()