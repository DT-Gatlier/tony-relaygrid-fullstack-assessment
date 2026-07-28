import enum
import uuid

from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class SubmissionStatus(str, enum.Enum):
    ACCEPTED = "ACCEPTED"
    DUPLICATE = "DUPLICATE"
    REJECTED = "REJECTED"


class EventSubmission(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "event_submissions"
    __table_args__ = (
        UniqueConstraint(
            "warehouse_client_id", "event_id",
            name="uq_event_submissions_client_event_id",
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    warehouse_client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("warehouse_clients.id", ondelete="CASCADE"), nullable=False
    )
    parcel_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("parcels.id", ondelete="SET NULL"), nullable=True
    )
    event_id: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[SubmissionStatus] = mapped_column(
        Enum(SubmissionStatus, name="submission_status"), nullable=False
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)

    parcel_event: Mapped["ParcelEvent | None"] = relationship(
        back_populates="submission", uselist=False
    )