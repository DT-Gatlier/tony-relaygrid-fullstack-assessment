import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentPrincipal, get_current_principal, require_roles
from app.models import Organization, UserRole
from app.schemas import (
    OrganizationCreateRequest,
    OrganizationListResponse,
    OrganizationOut,
    OrganizationUpdateRequest,
)

router = APIRouter(prefix="/api/organizations", tags=["organizations"])


def _get_organization_or_404(db: Session, organization_id: uuid.UUID) -> Organization:
    organization = db.get(Organization, organization_id)
    if organization is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")
    return organization


def _assert_can_access(principal: CurrentPrincipal, organization_id: uuid.UUID) -> None:
    """
    PLATFORM_ADMIN can access any organization. Everyone else can only
    access their own - same 404 as create_parcel uses, never a 403, so a
    MEMBER can't distinguish 'not yours' from 'doesn't exist'.
    """
    if principal.role == UserRole.PLATFORM_ADMIN:
        return
    if principal.organization_id != organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")


@router.get("", response_model=OrganizationListResponse)
def list_organizations(
    name: str | None = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    # principal: CurrentPrincipal = Depends(require_roles(UserRole.PLATFORM_ADMIN)),
    db: Session = Depends(get_db),
) -> OrganizationListResponse:
    query = select(Organization)
    count_query = select(func.count()).select_from(Organization)

    if name:
        pattern = f"%{name}%"
        query = query.where(Organization.name.ilike(pattern))
        count_query = count_query.where(Organization.name.ilike(pattern))

    total = db.scalar(count_query) or 0

    query = query.order_by(Organization.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    organizations = db.scalars(query).all()

    return OrganizationListResponse(
        items=[OrganizationOut.model_validate(o) for o in organizations],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
def create_organization(
    body: OrganizationCreateRequest,
    
    db: Session = Depends(get_db),
) -> OrganizationOut:
    organization = Organization(name=body.name, slug=body.slug)
    db.add(organization)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An organization with this slug already exists.",
        )
    db.refresh(organization)
    return OrganizationOut.model_validate(organization)


@router.get("/{organization_id}", response_model=OrganizationOut)
def get_organization(
    organization_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> OrganizationOut:
    _assert_can_access(principal, organization_id)
    organization = _get_organization_or_404(db, organization_id)
    return OrganizationOut.model_validate(organization)


@router.patch("/{organization_id}", response_model=OrganizationOut)
def update_organization(
    organization_id: uuid.UUID,
    body: OrganizationUpdateRequest,
    principal: CurrentPrincipal = Depends(require_roles(UserRole.PLATFORM_ADMIN)),
    db: Session = Depends(get_db),
) -> OrganizationOut:
    organization = _get_organization_or_404(db, organization_id)

    if body.name is not None:
        organization.name = body.name
    if body.slug is not None:
        organization.slug = body.slug

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An organization with this slug already exists.",
        )
    db.refresh(organization)
    return OrganizationOut.model_validate(organization)


@router.delete("/{organization_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_organization(
    organization_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(require_roles(UserRole.PLATFORM_ADMIN)),
    db: Session = Depends(get_db),
) -> None:
    organization = _get_organization_or_404(db, organization_id)
    db.delete(organization)
    db.commit()