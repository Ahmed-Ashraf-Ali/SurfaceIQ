from sqlalchemy.orm import Session

from backend.app.db.repository import count_users, create_user
from backend.app.db.session import SessionLocal
from backend.app.services.auth import hash_password

DEFAULT_USERS = (
    ("inspector1", "inspector123", "inspector"),
    ("inspector2", "inspector123", "inspector"),
    ("supervisor1", "supervisor123", "supervisor"),
)


def ensure_default_users(session: Session) -> bool:
    """Seed local demo accounts when the users table is empty."""

    if count_users(session) > 0:
        return False

    for username, password, role in DEFAULT_USERS:
        create_user(
            session=session,
            username=username,
            password_hash=hash_password(password),
            role=role,
        )

    return True


if __name__ == "__main__":
    with SessionLocal() as db:
        with db.begin():
            seeded = ensure_default_users(db)
    print("Seeded default users." if seeded else "Users already present.")
