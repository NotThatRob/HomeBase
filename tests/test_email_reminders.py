import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.user import User
from app.services.email_reminders import users_due_for_digest, users_for_digest


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    User.__table__.create(engine)
    with Session(engine) as session:
        for username, active, enabled, frequency, time, email in [
            ("active", True, True, "daily", "08:00", "active@example.com"),
            ("disabled", False, True, "daily", "08:00", "disabled@example.com"),
            ("opted_out", True, False, "daily", "08:00", "opted_out@example.com"),
            ("weekly", True, True, "weekly", "08:00", "weekly@example.com"),
            ("later", True, True, "daily", "09:00", "later@example.com"),
            ("no_email", True, True, "daily", "08:00", ""),
        ]:
            session.add(
                User(
                    username=username,
                    display_name=username,
                    email=email,
                    password_hash="unused",
                    is_active=active,
                    email_digest_enabled=enabled,
                    email_digest_frequency=frequency,
                    email_digest_time=time,
                )
            )
        session.commit()
        yield session
    engine.dispose()


def test_digest_recipients_exclude_disabled_users(db):
    assert [user.username for user in users_for_digest(db, "daily")] == ["active", "later"]


def test_due_digest_recipients_exclude_disabled_users(db):
    assert [user.username for user in users_due_for_digest(db, "daily", "08:00")] == ["active"]
