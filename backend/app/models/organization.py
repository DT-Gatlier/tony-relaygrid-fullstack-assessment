from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Organization(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)

    users: Mapped[list["User"]] = relationship(back_populates="organization")
    parcels: Mapped[list["Parcel"]] = relationship(back_populates="organization")
    warehouse_clients: Mapped[list["WarehouseClient"]] = relationship(
        back_populates="organization"
    )