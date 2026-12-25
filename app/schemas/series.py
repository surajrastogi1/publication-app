import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class SeriesBase(BaseModel):
    publication_id: uuid.UUID
    name: str = Field(..., min_length=1, max_length=150)
    description: str | None = None


class SeriesCreate(SeriesBase):
    pass


class SeriesUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=150)
    description: str | None = None
    is_active: bool | None = None


class SeriesResponse(SeriesBase):
    id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DistributorSeriesCreate(BaseModel):
    distributor_id: uuid.UUID
    series_id: uuid.UUID


class DistributorSeriesResponse(BaseModel):
    id: uuid.UUID
    distributor_id: uuid.UUID
    series_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)