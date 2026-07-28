import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import CurrentPrincipal, get_current_principal, require_roles
from app.models import Parcel, UserRole
from app.schemas import ParcelCreateRequest, ParcelDetailOut, ParcelListResponse, ParcelOut

router = APIRouter(prefix="/api/parcels", tags=["parcels"])


def _resolve_organization_id(
    principal: CurrentPrincipal, requested_organization_id: uuid.UUID | None
) -> uuid.UUID:
    """
    This is THE organization-isolation rule, in one place:

    - MEMBER / ORG_ADMIN: always use the org embedded in their own
      verified token. Any organization_id they pass in a query param or
      body is silently ignored - they cannot select a different
      organization no matter what they send.
    - PLATFORM_ADMIN: may explicitly view a specific organization by
      passing organization_id; if omitted, defaults to their own.
    """
    if principal.role == UserRole.PLATFORM_ADMIN and requested_organization_id is not None:
        return requested_organization_id
    return principal.organization_id


@router.get("", response_model=ParcelListResponse)
def list_parcels(
    tracking_code: str | None = Query(default=None, max_length=64),
    status_filter: str | None = Query(default=None, alias="status"),
    organization_id: uuid.UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> ParcelListResponse:
    org_id = _resolve_organization_id(principal, organization_id)

    query = select(Parcel).where(Parcel.organization_id == org_id)
    count_query = select(func.count()).select_from(Parcel).where(Parcel.organization_id == org_id)

    if tracking_code:
        pattern = f"%{tracking_code}%"
        query = query.where(Parcel.tracking_code.ilike(pattern))
        count_query = count_query.where(Parcel.tracking_code.ilike(pattern))

    if status_filter:
        query = query.where(Parcel.status == status_filter)
        count_query = count_query.where(Parcel.status == status_filter)

    total = db.scalar(count_query) or 0

    query = query.order_by(Parcel.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    parcels = db.scalars(query).all()

    return ParcelListResponse(
        items=[ParcelOut.model_validate(p) for p in parcels],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ParcelOut, status_code=status.HTTP_201_CREATED)
def create_parcel(
    body: ParcelCreateRequest,
    organization_id: uuid.UUID | None = Query(default=None),
    principal: CurrentPrincipal = Depends(
        require_roles(UserRole.ORG_ADMIN, UserRole.PLATFORM_ADMIN)
    ),
    db: Session = Depends(get_db),
) -> ParcelOut:
    org_id = _resolve_organization_id(principal, organization_id)

    parcel = Parcel(
        organization_id=org_id,
        tracking_code=body.tracking_code,
        description=body.description,
    )
    db.add(parcel)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A parcel with this tracking code already exists in this organization.",
        )
    db.refresh(parcel)
    return ParcelOut.model_validate(parcel)


@router.get("/{tracking_code}", response_model=ParcelDetailOut)
def get_parcel(
    tracking_code: str,
    organization_id: uuid.UUID | None = Query(default=None),
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> ParcelDetailOut:
    org_id = _resolve_organization_id(principal, organization_id)

    parcel = db.scalar(
        select(Parcel)
        .options(selectinload(Parcel.events))
        .where(
            Parcel.organization_id == org_id,
            Parcel.tracking_code == tracking_code,
        )
    )
    if parcel is None:
        # Same 404 whether the parcel doesn't exist at all, or exists but
        # belongs to a different organization. This is deliberate: it
        # never reveals to a caller in Org A whether a given tracking
        # code exists in Org B.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parcel not found.")

    return ParcelDetailOut.model_validate(parcel)