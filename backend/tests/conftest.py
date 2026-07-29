"""
Test isolation strategy:

Most tests use `db_session` + `client`, which wrap each test in an outer
transaction that is ALWAYS rolled back at the end - even though our
application code calls `db.commit()` internally. This works via a
standard SQLAlchemy pattern: we open a real transaction, then a nested
SAVEPOINT; when application code calls commit(), only the SAVEPOINT ends,
and we immediately open a new one, so the outer transaction (and
therefore all writes) is never actually persisted. This makes tests fast,
fully isolated from each other, and leaves the database exactly as it
was before the test run - deterministic, with no external cleanup step
needed.

The one deliberate exception is the concurrency test in
test_ingest_concurrency.py, which needs genuinely separate database
connections (to realistically simulate two application instances racing
each other) and therefore cannot use this shared-connection trick - see
that file for how it cleans up after itself instead.
"""
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import get_db
from app.main import app
from app.models import EventType, Organization, Parcel, ParcelStatus, User, UserRole, WarehouseClient
from app.security import create_access_token, generate_api_key, hash_password

engine = create_engine(settings.database_url)


@pytest.fixture()
def db_session():
    connection = engine.connect()
    outer_transaction = connection.begin()
    session = sessionmaker(bind=connection)()

    nested = connection.begin_nested()

    @event.listens_for(session, "after_transaction_end")
    def _restart_savepoint(sess, trans):
        nonlocal nested
        if not nested.is_active:
            nested = connection.begin_nested()

    yield session

    session.close()
    outer_transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db_session: Session):
    def _get_db_override():
        yield db_session

    app.dependency_overrides[get_db] = _get_db_override
    yield TestClient(app)
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Factories - build small, fictional, self-contained test data on demand.
# ---------------------------------------------------------------------------


class Factory:
    def __init__(self, db: Session):
        self.db = db

    def organization(self, name: str = "Test Org", slug: str | None = None) -> Organization:
        org = Organization(name=name, slug=slug or f"test-org-{uuid.uuid4().hex[:8]}")
        self.db.add(org)
        self.db.flush()
        return org

    def user(
        self,
        organization: Organization,
        *,
        email: str | None = None,
        password: str = "correct-horse-battery-staple",
        role: UserRole = UserRole.MEMBER,
    ) -> tuple[User, str]:
        """Returns (user, plaintext_password) - the plaintext is only ever
        used within the test itself, to log in."""
        user = User(
            organization_id=organization.id,
            email=email or f"user-{uuid.uuid4().hex[:8]}@example.test",
            hashed_password=hash_password(password),
            role=role,
        )
        self.db.add(user)
        self.db.flush()
        return user, password

    def token_for(self, user: User) -> str:
        return create_access_token(
            user_id=user.id, organization_id=user.organization_id, role=user.role
        )

    def parcel(
        self,
        organization: Organization,
        *,
        tracking_code: str | None = None,
        status: ParcelStatus = ParcelStatus.CREATED,
    ) -> Parcel:
        parcel = Parcel(
            organization_id=organization.id,
            tracking_code=tracking_code or f"TRK{uuid.uuid4().hex[:8].upper()}",
            status=status,
        )
        self.db.add(parcel)
        self.db.flush()
        return parcel

    def warehouse_client(
        self, organization: Organization, *, revoked: bool = False
    ) -> tuple[WarehouseClient, str]:
        """Returns (warehouse_client, raw_api_key)."""
        raw_key, prefix, key_hash = generate_api_key()
        from datetime import datetime, timezone

        wc = WarehouseClient(
            organization_id=organization.id,
            name="Test Warehouse Scanner",
            key_prefix=prefix,
            key_hash=key_hash,
            revoked_at=datetime.now(timezone.utc) if revoked else None,
        )
        self.db.add(wc)
        self.db.flush()
        return wc, raw_key


@pytest.fixture()
def factory(db_session: Session) -> Factory:
    return Factory(db_session)


# Re-exported for tests that want the raw EventType enum without importing app.models directly.
__all__ = ["client", "db_session", "factory", "Factory", "EventType"]