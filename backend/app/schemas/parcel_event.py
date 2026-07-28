import uuid
from datetime import datetime, timedelta, timezone

from pydantic import BaseModel, Field, field_validator

from app.models import EventType, SubmissionStatus


class EventIngestRequest(BaseModel):
    event_id: str = Field(min_length=1, max_length=128)
    event_type: EventType
    occurred_at: datetime
    location_code: str | None = Field(default=None, max_length=32)
    metadata: dict = Field(default_factory=dict)

    @field_validator("occurred_at")
    @classmethod
    def reject_unreasonable_timestamps(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("occurred_at must include a timezone.")
        now = datetime.now(timezone.utc)
        if v > now + timedelta(days=1):
            raise ValueError("occurred_at is too far in the future.")
        if v.year < 2000:
            raise ValueError("occurred_at is not a plausible timestamp.")
        return v


class EventIngestResponse(BaseModel):
    submission_id: uuid.UUID
    status: SubmissionStatus
    is_retry: bool
    parcel_event_id: uuid.UUID | None
    rejection_reason: str | None