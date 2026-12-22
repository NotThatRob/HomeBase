import json
from datetime import date, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.cli import send_digests as cli
from app.database import Base
from app.models import Asset, MaintenanceTask, User


@pytest.fixture
def session_factory():
    engine = create_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as session:
        user = User(
            username="active",
            display_name="Active",
            email="active@example.com",
            password_hash="unused",
            email_digest_enabled=True,
        )
        session.add(user)
        session.flush()
        asset = Asset(name="Furnace", category="home", visibility="shared", created_by_id=user.id)
        session.add(asset)
        session.flush()
        session.add(
            MaintenanceTask(
                asset_id=asset.id,
                title="Replace filter",
                schedule_type="one_time",
                next_due=date.today() - timedelta(days=1),
                created_by_id=user.id,
            )
        )
        session.commit()
    yield factory
    engine.dispose()


def test_dry_run_output_does_not_include_email_addresses(session_factory, monkeypatch, capsys):
    monkeypatch.setattr(cli, "get_session_factory", lambda: session_factory)
    monkeypatch.setattr(cli, "setup_logging", lambda settings: None)

    assert cli.run(["--frequency", "daily", "--dry-run"]) == 0

    output = capsys.readouterr()
    result = json.loads(output.out)
    assert result["status"] == "dry_run"
    assert result["user_id"]
    assert "active@example.com" not in output.out + output.err
