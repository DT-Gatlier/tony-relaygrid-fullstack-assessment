"""
A deliberately simple bearer-token mechanism, as the assessment brief
explicitly permits ("It does not need to be a complete identity
product.").

The token is: base64url(JSON payload) + "." + HMAC-SHA256 signature of
that payload, using APP_SECRET as the key. This is the same fundamental
idea as a JWT (signed, stateless, tamper-evident, expiring) implemented
directly with the standard library instead of pulling in a JWT
dependency - fewer moving parts for this assessment's scope, while
remaining a legitimate, well-understood construction (sign-then-encode,
constant-time verification, explicit expiry).

Trade-off, stated explicitly: this is NOT revocable before its natural
expiry (no server-side session store to delete from). We accept that by
keeping the token lifetime short (see ACCESS_TOKEN_TTL_SECONDS). A
production identity system would add a revocation/session store, refresh
tokens, and rotation - out of scope here.
"""
import base64
import hashlib
import hmac
import json
import time
import uuid
from dataclasses import dataclass

from app.config import settings
from app.models import UserRole

ACCESS_TOKEN_TTL_SECONDS = 60 * 60 * 8  # 8 hours


@dataclass(frozen=True)
class TokenPayload:
    user_id: uuid.UUID
    organization_id: uuid.UUID
    role: UserRole
    expires_at: int


def _sign(payload_b64: bytes) -> str:
    signature = hmac.new(
        settings.app_secret.encode("utf-8"), payload_b64, hashlib.sha256
    ).digest()
    return base64.urlsafe_b64encode(signature).decode("utf-8").rstrip("=")


def create_access_token(*, user_id: uuid.UUID, organization_id: uuid.UUID, role: UserRole) -> str:
    payload = {
        "user_id": str(user_id),
        "organization_id": str(organization_id),
        "role": role.value,
        "exp": int(time.time()) + ACCESS_TOKEN_TTL_SECONDS,
    }
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).rstrip(b"=")
    signature = _sign(payload_b64)
    return f"{payload_b64.decode('utf-8')}.{signature}"


def decode_access_token(token: str) -> TokenPayload | None:
    """Returns None for any invalid, tampered, malformed, or expired token."""
    try:
        payload_b64_str, signature = token.split(".")
    except ValueError:
        return None

    payload_b64 = payload_b64_str.encode("utf-8")
    expected_signature = _sign(payload_b64)

    # constant-time comparison - do not use `==` for secrets/signatures
    if not hmac.compare_digest(signature, expected_signature):
        return None

    try:
        padded = payload_b64 + b"=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))
        expires_at = int(payload["exp"])
        if expires_at < int(time.time()):
            return None
        return TokenPayload(
            user_id=uuid.UUID(payload["user_id"]),
            organization_id=uuid.UUID(payload["organization_id"]),
            role=UserRole(payload["role"]),
            expires_at=expires_at,
        )
    except (KeyError, ValueError, TypeError):
        return None
