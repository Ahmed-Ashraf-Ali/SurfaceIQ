import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from typing import Literal

from fastapi import Header, HTTPException, status

from backend.app.config import AUTH_SECRET_KEY, AUTH_TOKEN_TTL_SECONDS


UserRole = Literal["inspector", "supervisor"]

PBKDF2_ITERATIONS = 120_000


@dataclass(frozen=True)
class AuthenticatedUser:
    id: int
    username: str
    role: UserRole


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-SHA256 with a random salt."""

    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return (
        f"pbkdf2_sha256${PBKDF2_ITERATIONS}$"
        f"{salt.hex()}${digest.hex()}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-SHA256 hash."""

    try:
        algorithm, iter_text, salt_hex, digest_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iter_text)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False

    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual, expected)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode((encoded + padding).encode("ascii"))


def create_access_token(
    user_id: int,
    username: str,
    role: UserRole,
    ttl_seconds: int = AUTH_TOKEN_TTL_SECONDS,
) -> str:
    """Create an HMAC-SHA256 signed bearer token for an authenticated user."""

    payload = {
        "sub": user_id,
        "username": username,
        "role": role,
        "exp": int(time.time()) + ttl_seconds,
    }
    payload_bytes = json.dumps(
        payload,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    encoded_payload = _b64url_encode(payload_bytes)
    signature = hmac.new(
        AUTH_SECRET_KEY.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{encoded_payload}.{_b64url_encode(signature)}"


def decode_access_token(token: str) -> AuthenticatedUser:
    """Validate an access token and return the authenticated user claims."""

    try:
        encoded_payload, encoded_signature = token.split(".", 1)
    except ValueError as error:
        raise ValueError("Malformed token.") from error

    expected_signature = hmac.new(
        AUTH_SECRET_KEY.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).digest()

    try:
        actual_signature = _b64url_decode(encoded_signature)
    except Exception as error:
        raise ValueError("Invalid token encoding.") from error

    if not hmac.compare_digest(
        _b64url_encode(expected_signature),
        encoded_signature,
    ):
        raise ValueError("Invalid token signature.")

    try:
        payload = json.loads(_b64url_decode(encoded_payload).decode("utf-8"))
        user_id = int(payload["sub"])
        username = str(payload["username"])
        role = payload["role"]
        exp = int(payload["exp"])
    except (KeyError, ValueError, TypeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid token payload.") from error

    if role not in ("inspector", "supervisor"):
        raise ValueError("Invalid user role.")

    if exp < int(time.time()):
        raise ValueError("Token expired.")

    return AuthenticatedUser(id=user_id, username=username, role=role)


def get_current_user(
    authorization: str | None = Header(default=None),
) -> AuthenticatedUser:
    """FastAPI dependency that extracts and validates the Bearer token."""

    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return decode_access_token(token.strip())
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error


def ensure_inspection_access(record, current_user: AuthenticatedUser) -> None:
    """Enforce Supervisor-all / Inspector-own access rules on an inspection."""

    if current_user.role == "supervisor":
        return

    if record.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this inspection.",
        )
