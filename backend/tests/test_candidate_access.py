from unittest.mock import patch
from uuid import uuid4

from auth.permissions import can_access_candidate_record


def test_candidate_denied_other_users_record():
    actor = uuid4()
    candidate = uuid4()
    org = uuid4()

    with (
        patch("auth.permissions.is_organization_member", return_value=True),
        patch("auth.permissions.has_permission", return_value=True),
        patch("auth.permissions.has_role", side_effect=lambda db, u, o, role: role == "candidate"),
    ):
        assert not can_access_candidate_record(
            None, actor, candidate, org, "practice:view"
        )


def test_unassigned_coach_denied():
    actor = uuid4()
    candidate = uuid4()
    org = uuid4()

    with (
        patch("auth.permissions.is_organization_member", return_value=True),
        patch("auth.permissions.has_permission", return_value=True),
        patch("auth.permissions.has_role", side_effect=lambda db, u, o, role: role == "coach"),
        patch("auth.permissions.is_assigned_coach", return_value=False),
    ):
        assert not can_access_candidate_record(
            None, actor, candidate, org, "candidate:review"
        )


def test_permission_missing_denied():
    with (
        patch("auth.permissions.is_organization_member", return_value=True),
        patch("auth.permissions.has_permission", return_value=False),
    ):
        assert not can_access_candidate_record(
            None, uuid4(), uuid4(), uuid4(), "candidate:review"
        )


def test_organization_boundary_denied():
    with patch(
        "auth.permissions.is_organization_member",
        return_value=False,
    ):
        assert not can_access_candidate_record(
            None, uuid4(), uuid4(), uuid4(), "candidate:review"
        )


def test_candidate_can_access_own_record():
    candidate_id = uuid4()
    organization_id = uuid4()

    with (
        patch(
            "auth.permissions.is_organization_member",
            return_value=True,
        ),
        patch(
            "auth.permissions.has_permission",
            return_value=True,
        ),
        patch(
            "auth.permissions.has_role",
            side_effect=lambda db, u, o, role: (
                role == "candidate"
            ),
        ),
    ):
        assert can_access_candidate_record(
            None,
            candidate_id,
            candidate_id,
            organization_id,
            "practice:view",
        ) is True


def test_assigned_coach_can_access_candidate():
    coach_id = uuid4()
    candidate_id = uuid4()
    organization_id = uuid4()

    with (
        patch(
            "auth.permissions.is_organization_member",
            return_value=True,
        ),
        patch(
            "auth.permissions.has_permission",
            return_value=True,
        ),
        patch(
            "auth.permissions.has_role",
            side_effect=lambda db, u, o, role: (
                role == "coach"
            ),
        ),
        patch(
            "auth.permissions.is_assigned_coach",
            return_value=True,
        ),
    ):
        assert can_access_candidate_record(
            None,
            coach_id,
            candidate_id,
            organization_id,
            "candidate:review",
        ) is True


def test_organization_admin_can_access_own_organization():
    admin_id = uuid4()
    candidate_id = uuid4()
    organization_id = uuid4()

    with (
        patch(
            "auth.permissions.is_organization_member",
            return_value=True,
        ),
        patch(
            "auth.permissions.has_permission",
            return_value=True,
        ),
        patch(
            "auth.permissions.has_role",
            side_effect=lambda db, u, o, role: (
                role == "organization_admin"
            ),
        ),
    ):
        assert can_access_candidate_record(
            None,
            admin_id,
            candidate_id,
            organization_id,
            "candidate:review",
        ) is True
