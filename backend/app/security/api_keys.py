"""
Warehouse-client API key generation and verification.

Unlike passwords, API keys are long, random, high-entropy strings that a
human never chooses and never has to remember. An attacker cannot
meaningfully "guess" one via brute force in the way they can guess weak
passwords, so a slow hash (PBKDF2/bcrypt) isn't necessary here - a fast
SHA-256 hash of the key is standard practice and is what we use. We still
never store the raw key: only its hash, plus a short public prefix
for fast lookup.
"""
import hashlib
import hmac
import secrets

_PREFIX_LENGTH = 8


def generate_api_key() -> tuple[str, str, str]:
    """
    Returns (raw_key, key_prefix, key_hash).

    raw_key is shown to the user/admin exactly ONCE at creation time and
    is never stored or retrievable again - only its hash is kept.
    """
    raw_key = f"rg_{secrets.token_urlsafe(32)}"
    key_prefix = raw_key[:_PREFIX_LENGTH]
    key_hash = hash_api_key(raw_key)
    return raw_key, key_prefix, key_hash


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_api_key(raw_key), stored_hash)

def generate_warehouse_client_key() -> tuple[str, str, str]:
    """
    Returns (raw_key, key_prefix, key_hash).
    raw_key is shown to the caller exactly once and never stored.
    key_prefix is stored in plaintext so keys can be looked up/identified
    without needing to hash every stored key against the incoming one.
    key_hash is what's actually verified against on each request.
    """
    raw_key = secrets.token_urlsafe(32)
    key_prefix = raw_key[:10]
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    return raw_key, key_prefix, key_hash


def hash_warehouse_client_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()
