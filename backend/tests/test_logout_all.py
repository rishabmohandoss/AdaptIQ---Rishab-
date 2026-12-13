from functools import wraps
from unittest.mock import MagicMock

import pytest
from flask import g
from sqlalchemy.exc import SQLAlchemyError

import app as app_module


@pytest.fixture
def client(monkeypatch):
    # Replace authentication only for these route tests.
    # Real authentication remains covered by separate tests.
    def fake_clerk_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            g.user_id = "local_user_123"
            g.clerk_user_id = "clerk_user_123"
            g.clerk_session_id = "sess_current"
            return view(*args, **kwargs)
        return wrapper

    monkeypatch.setattr(
        app_module,
        "clerk_required",
        fake_clerk_required,
    )

    app = app_module.create_app()
    app.config["TESTING"] = True

    return app.test_client()


def test_logout_all_success(client, monkeypatch):
    session_factory = MagicMock()
    monkeypatch.setattr(
        app_module,
        "SessionLocal",
        session_factory,
    )

    local_revoke = MagicMock(return_value=3)
    clerk_revoke = MagicMock(return_value=3)

    monkeypatch.setattr(
        app_module,
        "revoke_all_local_sessions",
        local_revoke,
    )
    monkeypatch.setattr(
        app_module,
        "revoke_all_clerk_sessions",
        clerk_revoke,
    )

    response = client.post("/api/auth/logout-all")

    assert response.status_code == 200
    assert response.json["logged_out"] is True
    assert response.json["sign_in_required"] is True
    assert response.json["local_sessions_revoked"] == 3
    assert response.json["clerk_sessions_revoked"] == 3
    assert response.headers["Cache-Control"] == "no-store"

    local_revoke.assert_called_once_with(
        session_factory.begin.return_value.__enter__.return_value,
        "local_user_123",
    )
    clerk_revoke.assert_called_once_with("clerk_user_123")


def test_logout_all_database_failure(client, monkeypatch):
    session_factory = MagicMock()
    session_factory.begin.side_effect = SQLAlchemyError(
        "Database unavailable"
    )

    monkeypatch.setattr(
        app_module,
        "SessionLocal",
        session_factory,
    )

    clerk_revoke = MagicMock()
    monkeypatch.setattr(
        app_module,
        "revoke_all_clerk_sessions",
        clerk_revoke,
    )

    response = client.post("/api/auth/logout-all")

    assert response.status_code == 503
    clerk_revoke.assert_not_called()


def test_logout_all_clerk_failure(client, monkeypatch):
    session_factory = MagicMock()
    monkeypatch.setattr(
        app_module,
        "SessionLocal",
        session_factory,
    )

    monkeypatch.setattr(
        app_module,
        "revoke_all_local_sessions",
        MagicMock(return_value=2),
    )

    clerk_revoke = MagicMock(
        side_effect=RuntimeError("Clerk unavailable")
    )
    monkeypatch.setattr(
        app_module,
        "revoke_all_clerk_sessions",
        clerk_revoke,
    )

    response = client.post("/api/auth/logout-all")

    assert response.status_code == 503
    clerk_revoke.assert_called_once_with("clerk_user_123")
