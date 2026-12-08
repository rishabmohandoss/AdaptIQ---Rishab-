from datetime import datetime, timezone

from sqlalchemy import select

from db.models import Session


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
