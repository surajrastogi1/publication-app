import uuid
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict


DocumentType = Literal["purchase_pdf", "sales_pdf"]


class DocumentResponse(BaseModel):
    id: uuid.UUID
    file_name: str
    storage_path: str
    mime_type: str
    file_size_bytes: int | None
    document_type: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)