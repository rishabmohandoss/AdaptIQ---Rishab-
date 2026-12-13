from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from app import create_app


def test_authenticated_logout():
    app = create_app()
    app.config["TESTING"] = True

    user_id = uuid4()

    verified_state = SimpleNamespace(
        is_signed_in=True,
        payload={
            "iss": "https://test.clerk.accounts.dev",
            "sub": "user_test123",
            "sid": "sess_test123",
        },
    )

    env = {
        "CLERK_SECRET_KEY": "test_secret",
        "CLERK_ISSUER": "https://test.clerk.accounts.dev",
        "CLERK_AUDIENCE": "adaptiq-flask-api",
        "CLERK_AUTHORIZED_PARTIES": "http://localhost:3000",
    }

    with (
        patch.dict("os.environ", env),
        patch(
            "auth.clerk_auth.authenticate_request",
            return_value=verified_state,
        ),
        patch(
            "auth.clerk_auth.resolve_clerk_session",
            return_value=SimpleNamespace(id=user_id),
        ),
        patch("auth.clerk_auth.SessionLocal"),
        patch("app.SessionLocal"),
        patch(
            "app.revoke_local_session",
            return_value=True,
        ) as mock_revoke,
        patch(
            "app.revoke_clerk_session",
            return_value=True,
        ) as mock_clerk_revoke,
    ):
        response = app.test_client().post(
            "/api/auth/logout",
            headers={
                "Authorization": "Bearer test_token"
            },
        )
    mock_clerk_revoke.assert_called_once_with("sess_test123")
    assert response.status_code == 200

    assert response.json["message"] == "Session successfully revoked"
    assert response.json["logged_out"] is True

    mock_revoke.assert_called_once_with(
        mock_revoke.call_args.args[0],
        user_id,
        "sess_test123",
    )


def test_logout_without_token():
    app = create_app()
    app.config["TESTING"] = True

    env = {
        "CLERK_SECRET_KEY": "test_secret",
        "CLERK_ISSUER": "https://test.clerk.accounts.dev",
        "CLERK_AUDIENCE": "adaptiq-flask-api",
        "CLERK_AUTHORIZED_PARTIES": "http://localhost:3000",
    }

    verified_state = SimpleNamespace(
        is_signed_in=False,
        payload=None,
    )

    with (
        patch.dict("os.environ", env),
        patch(
            "auth.clerk_auth.authenticate_request",
            return_value=verified_state,
        ),
        patch("app.revoke_local_session") as mock_revoke,
    ):
        response = app.test_client().post(
            "/api/auth/logout"
        )

    assert response.status_code == 401
    assert response.json["error"]["code"] == "UNAUTHORIZED"

    mock_revoke.assert_not_called()


def test_logout_session_not_found():
    app = create_app()
    app.config["TESTING"] = True

    user_id = uuid4()

    verified_state = SimpleNamespace(
        is_signed_in=True,
        payload={
            "iss": "https://test.clerk.accounts.dev",
            "sub": "user_test123",
            "sid": "sess_test123",
        },
    )

    env = {
        "CLERK_SECRET_KEY": "test_secret",
        "CLERK_ISSUER": "https://test.clerk.accounts.dev",
        "CLERK_AUDIENCE": "adaptiq-flask-api",
        "CLERK_AUTHORIZED_PARTIES": "http://localhost:3000",
    }

    with (
        patch.dict("os.environ", env),
        patch(
            "auth.clerk_auth.authenticate_request",
            return_value=verified_state,
        ),
        patch(
            "auth.clerk_auth.resolve_clerk_session",
            return_value=SimpleNamespace(id=user_id),
        ),
        patch("auth.clerk_auth.SessionLocal"),
        patch("app.SessionLocal"),
        patch(
            "app.revoke_local_session",
            return_value=False,
        ) as mock_revoke,
    ):
        response = app.test_client().post(
            "/api/auth/logout",
            headers={
                "Authorization": "Bearer test_token",
            },
        )

    assert response.status_code == 409
    assert response.json["error"]["code"] == "SESSION_NOT_FOUND"
    mock_revoke.assert_called_once()


def test_logout_when_clerk_revocation_fails():
    app = create_app()
    app.config["TESTING"] = True

    user_id = uuid4()

    verified_state = SimpleNamespace(
        is_signed_in=True,
        payload={
            "iss": "https://test.clerk.accounts.dev",
            "sub": "user_test123",
            "sid": "sess_test123",
        },
    )

    env = {
        "CLERK_SECRET_KEY": "test_secret",
        "CLERK_ISSUER": "https://test.clerk.accounts.dev",
        "CLERK_AUDIENCE": "adaptiq-flask-api",
        "CLERK_AUTHORIZED_PARTIES": "http://localhost:3000",
    }

    with (
        patch.dict("os.environ", env),
        patch(
            "auth.clerk_auth.authenticate_request",
            return_value=verified_state,
        ),
        patch(
            "auth.clerk_auth.resolve_clerk_session",
            return_value=SimpleNamespace(id=user_id),
        ),
        patch("auth.clerk_auth.SessionLocal"),
        patch("app.SessionLocal"),
        patch(
            "app.revoke_local_session",
            return_value=True,
        ) as mock_local_revoke,
        patch(
            "app.revoke_clerk_session",
            side_effect=Exception("Clerk unavailable"),
        ) as mock_clerk_revoke,
    ):
        response = app.test_client().post(
            "/api/auth/logout",
            headers={
                "Authorization": "Bearer test_token",
            },
        )

    assert response.status_code == 503
    assert (
        response.json["error"]["code"]
        == "CLERK_REVOCATION_FAILED"
    )

    mock_local_revoke.assert_called_once()
    mock_clerk_revoke.assert_called_once_with(
        "sess_test123"
    )
