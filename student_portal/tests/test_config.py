from app import db
from app.models import User


def test_isolated_database(app):
    """Verify that tests use an empty, isolated database."""

    assert app.config["TESTING"] is True
    assert db.engine.url.get_backend_name() == "sqlite"
    assert db.engine.url.database == ":memory:"
    assert User.query.count() == 0
    assert app.config["WTF_CSRF_ENABLED"] is True
