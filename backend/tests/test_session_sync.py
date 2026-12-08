import os
import uuid
from datetime import datetime, timezone

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session as DBSession

from auth.session_sync import (
    resolve_clerk_session,
    SessionAccessDenied,
)
from db.models import User, Session


@pytest.fixture
def mock_clerk_session_details(monkeypatch):
    def setup(clerk_user_id):
        def fake_session_details(session_id):
            return {
                "user_id": clerk_user_id,
                "status": "active",
                "created_at": datetime.now(timezone.utc),
            }

        monkeypatch.setattr(
            "auth.session_sync.get_clerk_session_details",
            fake_session_details,
        )

    return setup


load_dotenv(".env")

source_url = make_url(os.environ["DATABASE_URL"])

if source_url.database != "adaptiq_dev":
    raise RuntimeError("Unexpected database configuration")

engine = create_engine(
    source_url.set(database="adaptiq_test")
)


@pytest.fixture
def db():
    with engine.connect() as connection:
        transaction = connection.begin()

        try:
            with DBSession(
                bind=connection,
                join_transaction_mode="create_savepoint",
            ) as session:
                yield session
        finally:
            transaction.rollback()


@pytest.fixture
def user(db):
    user = User(
        clerk_user_id=f"user_test_{uuid.uuid4().hex}",
        email=f"test_{uuid.uuid4().hex}@example.com",
        is_active=True,
    )

    db.add(user)
    db.flush()

    return user


def test_create_session(
    db, user, mock_clerk_session_details
):
    mock_clerk_session_details(user.clerk_user_id)

    clerk_session_id = f"sess_{uuid.uuid4().hex}"

    result = resolve_clerk_session(
        db,
        user.clerk_user_id,
        clerk_session_id,
    )

    assert result.id == user.id

    saved_session = db.scalar(
        select(Session).where(
            Session.clerk_session_id == clerk_session_id
        )
    )

    assert saved_session is not None
    assert saved_session.user_id == user.id


def test_existing_session_not_duplicated(
    db, user, mock_clerk_session_details
):
    mock_clerk_session_details(user.clerk_user_id)

    clerk_session_id = f"sess_{uuid.uuid4().hex}"

    resolve_clerk_session(
        db, user.clerk_user_id, clerk_session_id
    )

    resolve_clerk_session(
        db, user.clerk_user_id, clerk_session_id
    )

    sessions = db.scalars(
        select(Session).where(
            Session.clerk_session_id == clerk_session_id
        )
    ).all()

    assert len(sessions) == 1


def test_revoked_session_rejected(
    db, user, mock_clerk_session_details
):
    mock_clerk_session_details(user.clerk_user_id)

    clerk_session_id = f"sess_{uuid.uuid4().hex}"

    resolve_clerk_session(
        db, user.clerk_user_id, clerk_session_id
    )

    session = db.scalar(
        select(Session).where(
            Session.clerk_session_id == clerk_session_id
        )
    )

    session.revoked_at = datetime.now(timezone.utc)
    db.flush()

    with pytest.raises(SessionAccessDenied):
        resolve_clerk_session(
            db, user.clerk_user_id, clerk_session_id
        )


def test_disabled_user_rejected(
    db, user, mock_clerk_session_details
):
    mock_clerk_session_details(user.clerk_user_id)

    user.is_active = False
    db.flush()

    with pytest.raises(SessionAccessDenied):
        resolve_clerk_session(
            db,
            user.clerk_user_id,
            f"sess_{uuid.uuid4().hex}",
        )


def test_session_owner_mismatch(
    db, user, mock_clerk_session_details
):
    # The Clerk session belongs to the original user.
    mock_clerk_session_details(user.clerk_user_id)

    clerk_session_id = f"sess_{uuid.uuid4().hex}"

    resolve_clerk_session(
        db, user.clerk_user_id, clerk_session_id
    )

    other_user = User(
        clerk_user_id=f"user_other_{uuid.uuid4().hex}",
        email=f"other_{uuid.uuid4().hex}@example.com",
        is_active=True,
    )

    db.add(other_user)
    db.flush()

    # Another user must not access the original session.
    with pytest.raises(SessionAccessDenied):
        resolve_clerk_session(
            db,
            other_user.clerk_user_id,
            clerk_session_id,
        )


def test_session_created_before_logout_all_rejected(
    db, user, monkeypatch
):
    # The user signed out everywhere at 2:00 PM.
    logout_time = datetime(
        2026, 12, 8, 14, 0,
        tzinfo=timezone.utc,
    )

    user.sessions_revoked_before = logout_time
    db.flush()

    # An older Clerk session existed at 1:00 PM,
    # but was never registered in PostgreSQL.
    clerk_session_id = f"sess_{uuid.uuid4().hex}"

    def fake_session_details(session_id):
        assert session_id == clerk_session_id

        return {
            "user_id": user.clerk_user_id,
            "status": "active",
            "created_at": datetime(
                2026, 12, 8, 13, 0,
                tzinfo=timezone.utc,
            ),
        }

    monkeypatch.setattr(
        "auth.session_sync.get_clerk_session_details",
        fake_session_details,
    )

    # The old session must not regain access.
    with pytest.raises(SessionAccessDenied):
        resolve_clerk_session(
            db,
            user.clerk_user_id,
            clerk_session_id,
        )

    # No local session should have been created.
    saved_session = db.scalar(
        select(Session).where(
            Session.clerk_session_id == clerk_session_id
        )
    )

    assert saved_session is None


def test_clerk_revoked_session_rejected(
    db, user, monkeypatch
):
    clerk_session_id = f"sess_{uuid.uuid4().hex}"

    # Clerk reports that the session is revoked.
    def fake_session_details(session_id):
        assert session_id == clerk_session_id

        return {
            "user_id": user.clerk_user_id,
            "status": "revoked",
            "created_at": datetime.now(timezone.utc),
        }

    monkeypatch.setattr(
        "auth.session_sync.get_clerk_session_details",
        fake_session_details,
    )

    with pytest.raises(SessionAccessDenied):
        resolve_clerk_session(
            db,
            user.clerk_user_id,
            clerk_session_id,
        )

    # No local session should be created.
    saved_session = db.scalar(
        select(Session).where(
            Session.clerk_session_id == clerk_session_id
        )
    )

    assert saved_session is None
