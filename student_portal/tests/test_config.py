import pytest

from app import create_app, db
from app.models import User


def test_isolated_database(app):
    """Verify that tests use an empty, isolated database."""

    assert app.config["TESTING"] is True
    assert app.config["WTF_CSRF_ENABLED"] is True
    assert app.config["SQLALCHEMY_BINDS"] == {}

    with app.app_context():

        assert set(db.engines) == {None}
        assert db.engine.url.get_backend_name() == "sqlite"
        assert db.engine.url.database == ":memory:"
        assert User.query.count() == 0


def test_application_rejects_missing_secret_key():
    """CFG-001: Verify fail-secure initialisation without a secret key."""

    with pytest.raises(
        RuntimeError,
        match=r"SECRET_KEY must be configured in \.env"
    ):
        create_app({
            "TESTING": True,
            "SECRET_KEY": None,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_BINDS": {},
            "SQLALCHEMY_TRACK_MODIFICATIONS": False,
            "WTF_CSRF_ENABLED": True
        })
