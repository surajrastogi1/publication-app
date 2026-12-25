import uuid
from pathlib import Path
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.models.invoice import Document
from app.repositories import document as repo
from app.schemas.document import DocumentType
from app.services.storage import delete_file_if_exists, save_pdf_file


def upload_document(
    db: Session, file: UploadFile, document_type: DocumentType
) -> Document:
    storage_path, file_size = save_pdf_file(file, subfolder=document_type)
    try:
        return repo.create(
            db,
            file_name=Path(file.filename or "document.pdf").name,
            storage_path=storage_path,
            mime_type="application/pdf",
            file_size_bytes=file_size,
            document_type=document_type,
        )
    except Exception:
        delete_file_if_exists(storage_path)
        raise


def get_document(db: Session, document_id: uuid.UUID) -> Document:
    document = repo.get_by_id(db, document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    return document


def list_documents(
    db: Session,
    *,
    document_type: DocumentType | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Document]:
    return repo.list_all(db, document_type=document_type, skip=skip, limit=limit)


def get_document_file_path(db: Session, document_id: uuid.UUID) -> tuple[Document, Path]:
    document = get_document(db, document_id)
    path = Path(document.storage_path)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document file is missing from storage",
        )
    return document, path


def delete_document(db: Session, document_id: uuid.UUID) -> None:
    document = get_document(db, document_id)
    storage_path = document.storage_path
    repo.delete(db, document)
    delete_file_if_exists(storage_path)