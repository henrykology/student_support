import secrets

import pytest

from app import create_app, db


@pytest.fixture
def app():
    """Create an isolated application for automated testing."""

    test_app = create_app({
        "TESTING": True,
        "SECRET_KEY": secrets.token_hex(32),
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "WTF_CSRF_ENABLED": True
    })

    with test_app.app_context():

        # Verify database isolation before creating tables.
        assert db.engine.url.get_backend_name() == "sqlite"
        assert db.engine.url.database == ":memory:"

        db.create_all()

        try:
            yield test_app
        finally:
            db.session.remove()
            db.drop_all()
            # Ensure the in-memory database is fully cleared after tests.
            db.engine.dispose()


@pytest.fixture
def client(app):
    """Create a Flask test client."""
    return app.test_client()
