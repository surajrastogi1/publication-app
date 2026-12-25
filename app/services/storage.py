import uuid
from pathlib import Path
from fastapi import HTTPException, UploadFile, status
from app.core.config import settings

PDF_MAGIC_BYTES = b"%PDF-"


def save_pdf_file(file: UploadFile, subfolder: str) -> tuple[str, int]:
    """Validate and save an uploaded PDF file. Returns (storage_path, size_bytes)."""
    original_name = file.filename or "document.pdf"
    if not original_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf files are allowed",
        )

    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid content type. Expected application/pdf",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    content = file.file.read(max_bytes + 1)

    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB",
        )
    if not content.startswith(PDF_MAGIC_BYTES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header",
        )

    target_dir = Path(settings.UPLOAD_DIR) / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)

    stored_name = f"{uuid.uuid4().hex}.pdf"
    storage_path = target_dir / stored_name
    storage_path.write_bytes(content)

    # Store forward-slash relative path for cross-platform compatibility
    return storage_path.as_posix(), len(content)


def delete_file_if_exists(storage_path: str) -> None:
    path = Path(storage_path)
    if path.exists() and path.is_file():
        path.unlink()