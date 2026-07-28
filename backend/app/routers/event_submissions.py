import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentPrincipal, get_current_principal
from app.models import EventSubmission, SubmissionStatus, UserRole
from app.schemas import EventSubmissionListResponse, EventSubmissionOut

router = APIRouter(prefix="/api/event-submissions", tags=["event-submissions"])


def _resolve_organization_id(
    principal: CurrentPrincipal, requested_organization_id: uuid.UUID | None
) -> uuid.UUID:
    if principal.role == UserRole.PLATFORM_ADMIN and requested_organization_id is not None:
        return requested_organization_id
    return principal.organization_id


@router.get("", response_model=EventSubmissionListResponse)
def list_event_submissions(
    warehouse_client_id: uuid.UUID | None = Query(default=None),
    parcel_id: uuid.UUID | None = Query(default=None),
    status_filter: SubmissionStatus | None = Query(default=None, alias="status"),
    organization_id: uuid.UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> EventSubmissionListResponse:
    org_id = _resolve_organization_id(principal, organization_id)

    query = select(EventSubmission).where(EventSubmission.organization_id == org_id)
    count_query = (
        select(func.count()).select_from(EventSubmission).where(EventSubmission.organization_id == org_id)
    )

    if warehouse_client_id:
        query = query.where(EventSubmission.warehouse_client_id == warehouse_client_id)
        count_query = count_query.where(EventSubmission.warehouse_client_id == warehouse_client_id)

    if parcel_id:
        query = query.where(EventSubmission.parcel_id == parcel_id)
        count_query = count_query.where(EventSubmission.parcel_id == parcel_id)

    if status_filter:
        query = query.where(EventSubmission.status == status_filter)
        count_query = count_query.where(EventSubmission.status == status_filter)

    total = db.scalar(count_query) or 0

    query = (
        query.order_by(EventSubmission.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    submissions = db.scalars(query).all()

    return EventSubmissionListResponse(
        items=[EventSubmissionOut.model_validate(s) for s in submissions],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{submission_id}", response_model=EventSubmissionOut)
def get_event_submission(
    submission_id: uuid.UUID,
    organization_id: uuid.UUID | None = Query(default=None),
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> EventSubmissionOut:
    org_id = _resolve_organization_id(principal, organization_id)

    submission = db.scalar(
        select(EventSubmission).where(
            EventSubmission.organization_id == org_id,
            EventSubmission.id == submission_id,
        )
    )
    if submission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event submission not found.")

    return EventSubmissionOut.model_validate(submission)