import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class WarehouseClientCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class WarehouseClientOut(BaseModel):
    id: uuid.UUID
    name: str
    key_prefix: str
    revoked_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True


class WarehouseClientCreateResponse(WarehouseClientOut):
    api_key: str  # only ever present in the creation response, never again


class WarehouseClientUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)


class WarehouseClientListResponse(BaseModel):
    items: list[WarehouseClientOut]
    total: int
    page: int
    page_size: int