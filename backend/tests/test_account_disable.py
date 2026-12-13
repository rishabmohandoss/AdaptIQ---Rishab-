from unittest.mock import MagicMock, patch

import pytest

from auth.account_disable import disable_account


def test_disable_account_success():
    user = MagicMock()
    user.id = "user_123"
    user.clerk_user_id = "clerk_123"

    with (
        patch(
            "auth.account_disable.SessionLocal"
        ) as session_factory,
        patch(
            "auth.account_disable."
            "disable_user_and_revoke_sessions"
        ) as disable_local,
        patch(
            "auth.account_disable."
            "revoke_all_clerk_sessions"
        ) as revoke_clerk,
    ):
        db = (
            session_factory.begin.return_value
            .__enter__.return_value
        )
        db.scalar.return_value = user

        result = disable_account("user_123")

        assert result is True
        disable_local.assert_called_once_with(
            db, "user_123"
        )
        revoke_clerk.assert_called_once_with(
            "clerk_123"
        )


def test_disable_account_missing_user():
    with (
        patch(
            "auth.account_disable.SessionLocal"
        ) as session_factory,
        patch(
            "auth.account_disable."
            "revoke_all_clerk_sessions"
        ) as revoke_clerk,
    ):
        db = (
            session_factory.begin.return_value
            .__enter__.return_value
        )
        db.scalar.return_value = None

        assert disable_account("missing") is False
        revoke_clerk.assert_not_called()


def test_clerk_failure_is_not_silently_ignored():
    user = MagicMock()
    user.clerk_user_id = "clerk_123"

    with (
        patch(
            "auth.account_disable.SessionLocal"
        ) as session_factory,
        patch(
            "auth.account_disable."
            "disable_user_and_revoke_sessions"
        ),
        patch(
            "auth.account_disable."
            "revoke_all_clerk_sessions",
            side_effect=RuntimeError(
                "Clerk unavailable"
            ),
        ),
    ):
        db = (
            session_factory.begin.return_value
            .__enter__.return_value
        )
        db.scalar.return_value = user

        with pytest.raises(RuntimeError):
            disable_account("user_123")
