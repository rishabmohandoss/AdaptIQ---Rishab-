from datetime import datetime, timezone
from db.models import Session, User
from sqlalchemy import select


def revoke_local_session(db, user_id, clerk_session_id):
    """
    Revoke an existing local session.

    The caller is responsible for committing the transaction.
    This function does not revoke the session at Clerk.
    """
    session = db.scalar(
        select(Session)
        .where(
            Session.user_id == user_id,
            Session.clerk_session_id == clerk_session_id,
        )
        .with_for_update()
    )

    if session is None:
        return False

    if session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)

    return True



def revoke_all_local_sessions(db, user_id):
    """
    Revoke all local sessions and record a cutoff time.

    The caller manages the transaction.
    """
    if not user_id:
        return 0

    # Lock the user to coordinate concurrent changes.
    user = db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
    )

    if user is None:
        return 0

    now = datetime.now(timezone.utc)

    # Record the logout-all cutoff.
    user.sessions_revoked_before = now

    sessions = db.scalars(
        select(Session)
        .where(
            Session.user_id == user_id,
            Session.revoked_at.is_(None),
        )
        .with_for_update()
    ).all()

    for session in sessions:
        session.revoked_at = now

    return len(sessions)


def disable_user_and_revoke_sessions(db, user_id):
    """
    Disable a user and revoke their local sessions.

    Must be called only by a trusted, authorized
    administrative workflow.

    Caller manages the database transaction.
    """
    if not user_id:
        return False

    user = db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
    )

    if user is None:
        return False

    user.is_active = False

    # Also records sessions_revoked_before.
    revoke_all_local_sessions(db, user.id)

    db.flush()
    return True
