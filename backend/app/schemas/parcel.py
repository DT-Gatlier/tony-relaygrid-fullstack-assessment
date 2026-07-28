import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models import EventType, ParcelStatus


class ParcelCreateRequest(BaseModel):
    tracking_code: str = Field(min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=500)


class ParcelOut(BaseModel):
    id: uuid.UUID
    tracking_code: str
    status: ParcelStatus
    description: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class ParcelEventOut(BaseModel):
    id: uuid.UUID
    event_type: EventType
    occurred_at: datetime
    location_code: str | None
    event_metadata: dict

    class Config:
        from_attributes = True


class ParcelDetailOut(ParcelOut):
    events: list[ParcelEventOut]


class ParcelListResponse(BaseModel):
    items: list[ParcelOut]
    total: int
    page: int
    page_size: int
