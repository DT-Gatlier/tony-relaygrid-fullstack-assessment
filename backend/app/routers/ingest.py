from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_warehouse_client_from_key
from app.models import EventSubmission, Parcel, ParcelEvent, SubmissionStatus, WarehouseClient
from app.schemas import EventIngestRequest, EventIngestResponse

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


@router.post("/parcels/{tracking_code}/events", response_model=EventIngestResponse)
def ingest_parcel_event(
    tracking_code: str,
    body: EventIngestRequest,
    client: WarehouseClient = Depends(get_warehouse_client_from_key),
    db: Session = Depends(get_db),
) -> EventIngestResponse:
    org_id = client.organization_id

    # Idempotency check FIRST: if this (warehouse_client, event_id) pair
    # was already submitted, return the stored outcome instead of
    # reprocessing. Must happen before touching parcel/event tables.
    existing = db.scalar(
        select(EventSubmission).where(
            EventSubmission.warehouse_client_id == client.id,
            EventSubmission.event_id == body.event_id,
        )
    )
    if existing is not None:
        return EventIngestResponse(
            submission_id=existing.id,
            status=existing.status,
            is_retry=True,
            parcel_event_id=existing.parcel_event.id if existing.parcel_event else None,
            rejection_reason=existing.rejection_reason,
        )

    parcel = db.scalar(
        select(Parcel).where(
            Parcel.organization_id == org_id,
            Parcel.tracking_code == tracking_code,
        )
    )

    def _reject(reason: str) -> EventIngestResponse:
        submission = EventSubmission(
            organization_id=org_id,
            warehouse_client_id=client.id,
            parcel_id=parcel.id if parcel else None,
            event_id=body.event_id,
            status=SubmissionStatus.REJECTED,
            rejection_reason=reason,
            raw_payload=body.model_dump(mode="json"),
        )
        db.add(submission)
        db.commit()
        db.refresh(submission)
        return EventIngestResponse(
            submission_id=submission.id,
            status=submission.status,
            is_retry=False,
            parcel_event_id=None,
            rejection_reason=reason,
        )

    if parcel is None:
        return _reject("Parcel not found for this organization.")

    # Atomic accept: submission row + parcel_event row committed together.
    # The DB-level unique constraint on (warehouse_client_id, event_id) is
    # what actually protects against concurrent duplicate delivery - two
    # simultaneous requests with the same event_id will have one succeed
    # and one hit IntegrityError below, which we treat as a retry.
    submission = EventSubmission(
        organization_id=org_id,
        warehouse_client_id=client.id,
        parcel_id=parcel.id,
        event_id=body.event_id,
        status=SubmissionStatus.ACCEPTED,
        raw_payload=body.model_dump(mode="json"),
    )
    db.add(submission)
    try:
        db.flush()  # get submission.id without committing yet

        parcel_event = ParcelEvent(
            organization_id=org_id,
            parcel_id=parcel.id,
            submission_id=submission.id,
            event_type=body.event_type,
            occurred_at=body.occurred_at,
            location_code=body.location_code,
            event_metadata=body.metadata,
        )
        db.add(parcel_event)
        db.commit()
    except IntegrityError:
        db.rollback()
        # Someone else committed the same event_id between our idempotency
        # check and our insert. Re-fetch what they created and return it
        # as a retry.
        existing = db.scalar(
            select(EventSubmission).where(
                EventSubmission.warehouse_client_id == client.id,
                EventSubmission.event_id == body.event_id,
            )
        )
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Submission conflict could not be resolved.",
            )
        return EventIngestResponse(
            submission_id=existing.id,
            status=existing.status,
            is_retry=True,
            parcel_event_id=existing.parcel_event.id if existing.parcel_event else None,
            rejection_reason=existing.rejection_reason,
        )

    db.refresh(submission)
    db.refresh(parcel_event)

    return EventIngestResponse(
        submission_id=submission.id,
        status=submission.status,
        is_retry=False,
        parcel_event_id=parcel_event.id,
        rejection_reason=None,
    )