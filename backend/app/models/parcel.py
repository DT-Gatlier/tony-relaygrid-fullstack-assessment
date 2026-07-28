import enum
import uuid

from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ParcelStatus(str, enum.Enum):
    CREATED = "CREATED"
    IN_TRANSIT = "IN_TRANSIT"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    EXCEPTION = "EXCEPTION"


class Parcel(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "parcels"
    __table_args__ = (
        UniqueConstraint("organization_id", "tracking_code", name="uq_parcels_org_tracking_code"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tracking_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[ParcelStatus] = mapped_column(
        Enum(ParcelStatus, name="parcel_status"), nullable=False, default=ParcelStatus.CREATED
    )
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    organization: Mapped["Organization"] = relationship(back_populates="parcels")
    events: Mapped[list["ParcelEvent"]] = relationship(
        back_populates="parcel", order_by="ParcelEvent.occurred_at"
    )