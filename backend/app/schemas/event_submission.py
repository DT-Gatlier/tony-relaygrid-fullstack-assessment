import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models import SubmissionStatus


class EventSubmissionOut(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    warehouse_client_id: uuid.UUID
    parcel_id: uuid.UUID | None
    event_id: str
    status: SubmissionStatus
    rejection_reason: str | None
    raw_payload: dict
    created_at: datetime

    class Config:
        from_attributes = True


class EventSubmissionListResponse(BaseModel):
    items: list[EventSubmissionOut]
    total: int
    page: int
    page_size: int