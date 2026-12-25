import uuid
from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.document import DocumentResponse, DocumentType
from app.services import document as service

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def upload_pdf(
    file: UploadFile = File(...),
    document_type: DocumentType = Form("purchase_pdf"),
    db: Session = Depends(get_db),
):
    return service.upload_document(db, file, document_type)


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    document_type: DocumentType | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return service.list_documents(
        db, document_type=document_type, skip=skip, limit=limit
    )


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document_metadata(document_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.get_document(db, document_id)


@router.get("/{document_id}/download")
def download_document(document_id: uuid.UUID, db: Session = Depends(get_db)):
    document, path = service.get_document_file_path(db, document_id)
    return FileResponse(
        path=path,
        media_type=document.mime_type,
        filename=document.file_name,
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: uuid.UUID, db: Session = Depends(get_db)):
    service.delete_document(db, document_id)