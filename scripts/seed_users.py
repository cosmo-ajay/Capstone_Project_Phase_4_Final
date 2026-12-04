"""Create demo users from DEMO_ADMIN_PASSWORD and DEMO_VIEWER_PASSWORD. Never prints passwords."""
import os

from sqlalchemy import select

from app.database import UserRow, init_db, session_scope
from app.security import hash_password

USERS = [("admin", "admin", "DEMO_ADMIN_PASSWORD"), ("viewer", "viewer", "DEMO_VIEWER_PASSWORD")]


def seed() -> list[str]:
    init_db()
    created = []
    with session_scope() as session:
        for username, role, env_name in USERS:
            password = os.getenv(env_name)
            if not password:
                raise RuntimeError(f"{env_name} must be set")
            if session.scalar(select(UserRow).where(UserRow.username == username)) is None:
                session.add(UserRow(username=username, role=role, password_hash=hash_password(password)))
                created.append(username)
    return created


if __name__ == "__main__":
    print("created users:", seed() or "none (already present)")
