"""
This module is the single choke point every protected request passes
through. It answers one question: "who is making this request, and what
organization/role do they have?" - and every endpoint trusts THIS
answer, never anything the client claims in the request body.
"""
from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole
from app.security import decode_access_token
from sqlalchemy import select
from app.models import User, UserRole, WarehouseClient  
from app.security import decode_access_token, hash_warehouse_client_key  


class CurrentPrincipal:
    """The authenticated identity for this request."""

    def __init__(self, user: User) -> None:
        self.user_id = user.id
        self.organization_id = user.organization_id
        self.role = user.role


def get_current_principal(
    request: Request, db: Session = Depends(get_db)
) -> CurrentPrincipal:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed Authorization header.",
        )

    token = auth_header.removeprefix("Bearer ").strip()
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )

    # We re-load the user from the database on every request (rather than
    # trusting the token's embedded org/role forever) so that if an admin
    # changes a user's role or organization, or the user is deleted, the
    # change takes effect immediately rather than waiting out the token's
    # remaining lifetime.
    user = db.get(User, payload.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )

    return CurrentPrincipal(user)


def require_roles(*allowed_roles: UserRole) -> Callable[[CurrentPrincipal], CurrentPrincipal]:

    """
    Usage: Depends(require_roles(UserRole.ORG_ADMIN, UserRole.PLATFORM_ADMIN))
    Raises 403 if the current principal's role isn't in the allowed set.
    """

    def _check(principal: CurrentPrincipal = Depends(get_current_principal)) -> CurrentPrincipal:
        if principal.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return principal

    return _check

def get_warehouse_client_from_key(
    request: Request, db: Session = Depends(get_db)
) -> WarehouseClient:
    """
    The ingestion endpoint's equivalent of get_current_principal - but the
    identity here is a WarehouseClient, not a User, and it's proven by a
    static key rather than a signed token.

    We re-look-up the client by its key hash on every request (rather than
    caching anything), so a revoked key (revoked_at set) stops working
    immediately - no waiting out a token lifetime, because there is no
    token here to expire.
    """
    raw_key = request.headers.get("X-Client-Key")
    if not raw_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-Client-Key header.",
        )

    key_hash = hash_warehouse_client_key(raw_key)
    client = db.scalar(
        select(WarehouseClient).where(WarehouseClient.key_hash == key_hash)
    )

    if client is None or not client.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked client key.",
        )

    return client
