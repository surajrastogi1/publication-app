import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DistributorBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    business_name: str | None = Field(None, max_length=200)
    phone: str | None = Field(None, max_length=20)
    email: EmailStr | None = None
    gstin: str | None = Field(None, max_length=20)
    city: str | None = Field(None, max_length=100)
    state: str | None = Field(None, max_length=100)
    address: str | None = None


class DistributorCreate(DistributorBase):
    pass


class DistributorUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=200)
    business_name: str | None = Field(None, max_length=200)
    phone: str | None = Field(None, max_length=20)
    email: EmailStr | None = None
    gstin: str | None = Field(None, max_length=20)
    city: str | None = Field(None, max_length=100)
    state: str | None = Field(None, max_length=100)
    address: str | None = None
    is_active: bool | None = None


class DistributorResponse(DistributorBase):
    id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)