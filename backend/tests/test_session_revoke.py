from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

from auth.session_revoke import revoke_local_session
from auth.session_sync import (
    resolve_clerk_session,
    SessionAccessDenied,
)


def test_revoke_existing_session():
    db = MagicMock()
    user_id = uuid4()

    session = MagicMock()
    session.revoked_at = None
    db.scalar.return_value = session

    result = revoke_local_session(
        db, user_id, "sess_test123"
    )

    assert result is True
    assert session.revoked_at is not None
    assert session.revoked_at.tzinfo is not None


def test_revoke_missing_session():
    db = MagicMock()
    db.scalar.return_value = None

    result = revoke_local_session(
        db, uuid4(), "sess_missing"
    )

    assert result is False


def test_revoke_already_revoked_session():
    db = MagicMock()
    original_time = datetime(
        2026, 11, 1, tzinfo=timezone.utc
    )

    session = MagicMock()
    session.revoked_at = original_time
    db.scalar.return_value = session

    result = revoke_local_session(
        db, uuid4(), "sess_revoked"
    )

    assert result is True
    assert session.revoked_at == original_time


def test_revoked_session_cannot_be_resolved():
    db = MagicMock()
    user_id = uuid4()

    user = MagicMock()
    user.id = user_id
    user.is_active = True

    session = MagicMock()
    session.user_id = user_id
    session.revoked_at = datetime.now(timezone.utc)

    # First db.scalar() finds the user.
    # Second db.scalar() finds the revoked session.
    db.scalar.side_effect = [user, session]

    try:
        resolve_clerk_session(
            db, "user_test123", "sess_test123"
        )
        assert False, "Revoked session was accepted"
    except SessionAccessDenied:
        pass
