from functools import wraps
from unittest.mock import MagicMock

import pytest
from flask import g
from sqlalchemy.exc import SQLAlchemyError

import app as app_module


@pytest.fixture
def client(monkeypatch):
    def fake_clerk_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            g.user_id = "test_user_123"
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


def test_organization_permissions_success(
    client, monkeypatch
):
    session_factory = MagicMock()

    monkeypatch.setattr(
        app_module,
        "SessionLocal",
        session_factory,
    )

    membership_check = MagicMock(return_value=True)

    permissions_check = MagicMock(
        return_value=[
            "practice:view",
            "practice:create",
        ]
    )

    monkeypatch.setattr(
        app_module,
        "is_organization_member",
        membership_check,
    )

    monkeypatch.setattr(
        app_module,
        "get_user_permissions",
        permissions_check,
    )

    organization_id = (
        "123e4567-e89b-12d3-a456-426614174000"
    )

    response = client.get(
        f"/api/organizations/{organization_id}/permissions"
    )

    assert response.status_code == 200
    assert response.json["permissions"] == [
        "practice:view",
        "practice:create",
    ]

    assert response.headers["Cache-Control"] == "no-store"

    membership_check.assert_called_once()
    permissions_check.assert_called_once()


def test_organization_permissions_denied(
    client, monkeypatch
):
    session_factory = MagicMock()

    monkeypatch.setattr(
        app_module,
        "SessionLocal",
        session_factory,
    )

    monkeypatch.setattr(
        app_module,
        "is_organization_member",
        MagicMock(return_value=False),
    )

    permissions_check = MagicMock()

    monkeypatch.setattr(
        app_module,
        "get_user_permissions",
        permissions_check,
    )

    organization_id = (
        "123e4567-e89b-12d3-a456-426614174000"
    )

    response = client.get(
        f"/api/organizations/{organization_id}/permissions"
    )

    assert response.status_code == 403

    permissions_check.assert_not_called()


def test_organization_permissions_database_failure(
    client, monkeypatch
):
    session_factory = MagicMock()

    session_factory.return_value.__enter__.side_effect = (
        SQLAlchemyError("Database unavailable")
    )

    monkeypatch.setattr(
        app_module,
        "SessionLocal",
        session_factory,
    )

    organization_id = (
        "123e4567-e89b-12d3-a456-426614174000"
    )

    response = client.get(
        f"/api/organizations/{organization_id}/permissions"
    )

    assert response.status_code == 503
