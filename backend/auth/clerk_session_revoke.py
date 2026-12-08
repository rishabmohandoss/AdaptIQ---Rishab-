import os

from clerk_backend_api import Clerk


def revoke_clerk_session(clerk_session_id: str):
    """
    Revoke a session using Clerk's Backend API.

    Call only with a session ID obtained from a
    successfully verified Clerk identity.

    Raises an exception if Clerk revocation fails.
    """
    secret_key = os.getenv("CLERK_SECRET_KEY")

    if not secret_key:
        raise RuntimeError(
            "CLERK_SECRET_KEY is not configured"
        )

    if not clerk_session_id:
        raise ValueError(
            "Clerk session ID is required"
        )

    with Clerk(bearer_auth=secret_key) as clerk:
        clerk.sessions.revoke(
            session_id=clerk_session_id
        )

    return True
