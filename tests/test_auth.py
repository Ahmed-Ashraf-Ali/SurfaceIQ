import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException

from backend.app.main import login, read_current_user
from backend.app.schemas.auth import LoginRequest
from backend.app.services.auth import (
    AuthenticatedUser,
    create_access_token,
    decode_access_token,
    get_current_user,
    hash_password,
    verify_password,
)


class TestAuthServiceAndRoutes(unittest.TestCase):

    def test_password_hashing_and_verification(self):
        hashed = hash_password("inspector123")
        self.assertTrue(verify_password("inspector123", hashed))
        self.assertFalse(verify_password("wrong-password", hashed))
        self.assertFalse(verify_password("inspector123", "malformed-hash"))

    def test_token_round_trip_and_tamper_rejection(self):
        token = create_access_token(user_id=5, username="inspector1", role="inspector")
        claims = decode_access_token(token)
        self.assertEqual(claims.id, 5)
        self.assertEqual(claims.username, "inspector1")
        self.assertEqual(claims.role, "inspector")

        tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
        with self.assertRaises(ValueError):
            decode_access_token(tampered)

        tampered_payload = ("A" if token[0] != "A" else "B") + token[1:]
        with self.assertRaises(ValueError):
            decode_access_token(tampered_payload)

    def test_expired_token_rejected(self):
        expired = create_access_token(
            user_id=5,
            username="inspector1",
            role="inspector",
            ttl_seconds=-10,
        )
        with self.assertRaises(ValueError):
            decode_access_token(expired)

    def test_get_current_user_requires_bearer_header(self):
        with self.assertRaises(HTTPException) as ctx:
            get_current_user(authorization=None)
        self.assertEqual(ctx.exception.status_code, 401)

        with self.assertRaises(HTTPException) as ctx_scheme:
            get_current_user(authorization="Basic abc123")
        self.assertEqual(ctx_scheme.exception.status_code, 401)

    def test_login_route_and_me_route(self):
        user_row = SimpleNamespace(
            id=1,
            username="supervisor1",
            password_hash=hash_password("supervisor123"),
            role="supervisor",
        )
        session = MagicMock()
        with patch("backend.app.main.SessionLocal") as session_factory, patch(
            "backend.app.main.get_user_by_username",
            return_value=user_row,
        ):
            session_factory.return_value.__enter__.return_value = session
            token_response = login(
                LoginRequest(username="supervisor1", password="supervisor123")
            )

        self.assertEqual(token_response.token_type, "bearer")
        self.assertEqual(token_response.user.role, "supervisor")

        claims = get_current_user(
            authorization=f"Bearer {token_response.access_token}"
        )
        profile = read_current_user(current_user=claims)
        self.assertEqual(profile.username, "supervisor1")
        self.assertEqual(profile.role, "supervisor")

    def test_login_rejects_wrong_password(self):
        user_row = SimpleNamespace(
            id=1,
            username="inspector1",
            password_hash=hash_password("inspector123"),
            role="inspector",
        )
        session = MagicMock()
        with patch("backend.app.main.SessionLocal") as session_factory, patch(
            "backend.app.main.get_user_by_username",
            return_value=user_row,
        ):
            session_factory.return_value.__enter__.return_value = session
            with self.assertRaises(HTTPException) as ctx:
                login(LoginRequest(username="inspector1", password="wrong"))
        self.assertEqual(ctx.exception.status_code, 401)
