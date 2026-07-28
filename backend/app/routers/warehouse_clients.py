import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentPrincipal, get_current_principal, require_roles
from app.models import UserRole, WarehouseClient
from app.security import generate_warehouse_client_key
from app.models.base import utcnow
from app.schemas import (
    
    WarehouseClientCreateRequest,
    WarehouseClientCreateResponse,
    WarehouseClientListResponse,
    WarehouseClientOut,
    WarehouseClientUpdateRequest,
)

router = APIRouter(prefix="/api/warehouse-clients", tags=["warehouse-clients"])


def _resolve_organization_id(
    principal: CurrentPrincipal, requested_organization_id: uuid.UUID | None
) -> uuid.UUID:
    if principal.role == UserRole.PLATFORM_ADMIN and requested_organization_id is not None:
        return requested_organization_id
    return principal.organization_id


def _get_client_or_404(db: Session, organization_id: uuid.UUID, client_id: uuid.UUID) -> WarehouseClient:
    client = db.scalar(
        select(WarehouseClient).where(
            WarehouseClient.organization_id == organization_id,
            WarehouseClient.id == client_id,
        )
    )
    if client is None:
        # Same non-disclosure pattern as get_parcel: doesn't reveal
        # whether the client exists in a different organization.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse client not found.")
    return client


@router.get("", response_model=WarehouseClientListResponse)
def list_warehouse_clients(
    organization_id: uuid.UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> WarehouseClientListResponse:
    org_id = _resolve_organization_id(principal, organization_id)

    query = select(WarehouseClient).where(WarehouseClient.organization_id == org_id)
    count_query = (
        select(func.count()).select_from(WarehouseClient).where(WarehouseClient.organization_id == org_id)
    )

    total = db.scalar(count_query) or 0

    query = (
        query.order_by(WarehouseClient.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    clients = db.scalars(query).all()

    return WarehouseClientListResponse(
        items=[WarehouseClientOut.model_validate(c) for c in clients],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=WarehouseClientCreateResponse, status_code=status.HTTP_201_CREATED)
def create_warehouse_client(
    body: WarehouseClientCreateRequest,
    organization_id: uuid.UUID | None = Query(default=None),
    principal: CurrentPrincipal = Depends(
        require_roles(UserRole.ORG_ADMIN, UserRole.PLATFORM_ADMIN)
    ),
    db: Session = Depends(get_db),
) -> WarehouseClientCreateResponse:
    org_id = _resolve_organization_id(principal, organization_id)
    raw_key, key_prefix, key_hash = generate_warehouse_client_key()

    client = WarehouseClient(
        organization_id=org_id,
        name=body.name,
        key_prefix=key_prefix,
        key_hash=key_hash,
    )
    db.add(client)
    db.commit()
    db.refresh(client)

    # api_key is included ONLY here. It is never retrievable again -
    # only key_hash is persisted, so losing this response means the
    # caller must revoke and issue a new client key.
    return WarehouseClientCreateResponse(
        **WarehouseClientOut.model_validate(client).model_dump(),
        api_key=raw_key,
    )


@router.get("/{client_id}", response_model=WarehouseClientOut)
def get_warehouse_client(
    client_id: uuid.UUID,
    organization_id: uuid.UUID | None = Query(default=None),
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> WarehouseClientOut:
    org_id = _resolve_organization_id(principal, organization_id)
    client = _get_client_or_404(db, org_id, client_id)
    return WarehouseClientOut.model_validate(client)


@router.patch("/{client_id}", response_model=WarehouseClientOut)
def update_warehouse_client(
    client_id: uuid.UUID,
    body: WarehouseClientUpdateRequest,
    organization_id: uuid.UUID | None = Query(default=None),
    principal: CurrentPrincipal = Depends(
        require_roles(UserRole.ORG_ADMIN, UserRole.PLATFORM_ADMIN)
    ),
    db: Session = Depends(get_db),
) -> WarehouseClientOut:
    org_id = _resolve_organization_id(principal, organization_id)
    client = _get_client_or_404(db, org_id, client_id)

    if body.name is not None:
        client.name = body.name

    db.commit()
    db.refresh(client)
    return WarehouseClientOut.model_validate(client)


@router.delete("/{client_id}", response_model=WarehouseClientOut)
def revoke_warehouse_client(
    client_id: uuid.UUID,
    organization_id: uuid.UUID | None = Query(default=None),
    principal: CurrentPrincipal = Depends(
        require_roles(UserRole.ORG_ADMIN, UserRole.PLATFORM_ADMIN)
    ),
    db: Session = Depends(get_db),
) -> WarehouseClientOut:
    org_id = _resolve_organization_id(principal, organization_id)
    client = _get_client_or_404(db, org_id, client_id)

    if client.revoked_at is None:
        client.revoked_at = utcnow()
        db.commit()
        db.refresh(client)

    return WarehouseClientOut.model_validate(client)