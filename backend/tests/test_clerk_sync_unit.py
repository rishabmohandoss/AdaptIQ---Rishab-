import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from auth.clerk_sync import ClerkAccountLinkRequired, sync_clerk_user
from db.models import User


def test_verified_email_case_variants_do_not_create_or_link_another_user():
    with create_engine("sqlite://").begin() as connection:
        User.__table__.create(connection)
        with Session(bind=connection) as db:
            owner = User(clerk_user_id="user_original", email="Student@Example.com", is_active=True)
            db.add(owner)
            db.flush()

            with pytest.raises(ClerkAccountLinkRequired):
                sync_clerk_user(db, "user_different", " student@example.com ")

            assert sync_clerk_user(db, "user_original", "student@example.com").id == owner.id
            assert db.query(User).count() == 1


def test_new_users_are_stored_with_a_normalized_email():
    with create_engine("sqlite://").begin() as connection:
        User.__table__.create(connection)
        with Session(bind=connection) as db:
            user = sync_clerk_user(db, "user_new", " Student@Example.com ")
            assert user.email == "student@example.com"
