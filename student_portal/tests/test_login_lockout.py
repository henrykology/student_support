
"""Security regression tests for persistent authentication lockout.

AI-assisted test implementation, subject to student review and verification.
"""

import re
import time
from types import SimpleNamespace

import pytest

from app import db
from app.models import User, LoginAttempt, AuditLog
from app.login_security import identifier_key
import app.login_security as login_security


EMAIL = "lockout.student@example.com"
PASSWORD = "SyntheticTestPassword123!"
WRONG_PASSWORD = "IncorrectPassword456!"


def create_user(app, email=EMAIL, role="student", status="active"):
    """Create a synthetic account in the isolated test database."""

    with app.app_context():
        user = User(
            full_name="Lockout Test User",
            email=email,
            role=role,
            status=status
        )

        user.set_password(PASSWORD)

        db.session.add(user)
        db.session.commit()

        return user.id


def login(client, email=EMAIL, password=WRONG_PASSWORD):
    """Submit a login request with a genuine CSRF token."""

    page = client.get("/login")

    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"',
        page.get_data(as_text=True)
    )

    assert match is not None

    return client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": match.group(1)
        },
        follow_redirects=False
    )


def attempt_state(app, email=EMAIL):
    """Read persistent authentication state."""

    with app.app_context():
        attempt = db.session.get(
            LoginAttempt,
            identifier_key(email)
        )

        if attempt is None:
            return None

        return attempt.failed_attempts, attempt.locked_until


def trigger_lockout(client, email=EMAIL):
    """Perform five consecutive incorrect login attempts."""

    for _ in range(5):
        response = login(client, email=email)
        assert response.status_code == 200

    return response


def assert_not_authenticated(client):
    with client.session_transaction() as session:
        assert "_user_id" not in session


def expire_lockout(monkeypatch, locked_until):
    """Advance only the lockout service clock."""

    monkeypatch.setattr(
        login_security,
        "time",
        SimpleNamespace(
            time=lambda: locked_until + 1
        )
    )


def test_login_security_notice(client):
    """LOCK001: Display the configured authentication policy."""

    response = client.get("/login")

    assert response.status_code == 200
    assert b"Account security notice" in response.data
    assert b"15 minutes" in response.data


@pytest.mark.parametrize("remaining", [4, 3, 2, 1])
def test_remaining_attempt_warning(app, client, remaining):
    """LOCK002: Display the correct remaining attempt count."""

    create_user(app)

    for _ in range(5 - remaining):
        response = login(client)

    assert response.status_code == 200

    assert b"Invalid email address or password." in response.data

    if remaining == 1:
        assert b"only 1 login attempt remaining" in response.data
    else:
        assert (
            f"{remaining} login attempts remaining".encode()
            in response.data
        )

    assert attempt_state(app) == (5 - remaining, None)

    assert_not_authenticated(client)


def test_fifth_failure_locks_login(app, client):
    """LOCK003: Enforce the maximum failed-attempt threshold."""

    create_user(app)

    response = trigger_lockout(client)

    assert b"Maximum login attempts reached." in response.data
    assert b"temporarily locked for 15 minutes" in response.data

    count, locked_until = attempt_state(app)

    assert count == 5
    assert locked_until > int(time.time())

    assert_not_authenticated(client)


def test_correct_password_denied_during_lockout(app, client):
    """LOCK004: Correct credentials cannot bypass active lockout."""

    create_user(app)
    trigger_lockout(client)

    response = login(client, password=PASSWORD)

    assert response.status_code == 200
    assert b"Login temporarily locked." in response.data

    assert_not_authenticated(client)


def test_further_attempts_do_not_extend_lockout(app, client):
    """LOCK005: Repeated blocked attempts preserve expiry."""

    create_user(app)
    trigger_lockout(client)

    original_state = attempt_state(app)

    login(client)
    login(client, password=PASSWORD)

    assert attempt_state(app) == original_state


def test_successful_login_resets_counter(app, client):
    """LOCK006: Successful authentication clears failures."""

    user_id = create_user(app)

    login(client)
    login(client)

    assert attempt_state(app) == (2, None)

    response = login(client, password=PASSWORD)

    assert response.status_code == 302
    assert attempt_state(app) is None

    with client.session_transaction() as session:
        assert session["_user_id"] == str(user_id)


def test_expired_lockout_allows_login(app, client, monkeypatch):
    """LOCK007: Valid credentials work after lockout expiry."""

    create_user(app)
    trigger_lockout(client)

    _, locked_until = attempt_state(app)

    expire_lockout(monkeypatch, locked_until)

    response = login(client, password=PASSWORD)

    assert response.status_code == 302
    assert attempt_state(app) is None


def test_expired_lockout_resets_failure_count(
    app, client, monkeypatch
):
    """LOCK008: A new failure cycle begins after expiry."""

    create_user(app)
    trigger_lockout(client)

    _, locked_until = attempt_state(app)

    expire_lockout(monkeypatch, locked_until)

    response = login(client)

    assert b"4 login attempts remaining" in response.data
    assert attempt_state(app) == (1, None)


def test_counter_persists_across_clients(app, client):
    """LOCK009: A new browser session cannot bypass lockout."""

    create_user(app)

    for _ in range(4):
        login(client)

    second_client = app.test_client()

    response = login(second_client)

    assert b"Maximum login attempts reached." in response.data
    assert attempt_state(app)[0] == 5

    third_client = app.test_client()

    response = login(third_client, password=PASSWORD)

    assert b"Login temporarily locked." in response.data
    assert_not_authenticated(third_client)


def test_email_case_cannot_bypass_counter(app, client):
    """LOCK010: Normalised identifiers share the same counter."""

    create_user(app)

    login(client, email=EMAIL)
    login(client, email=EMAIL.upper())

    assert attempt_state(app) == (2, None)
    assert attempt_state(app, EMAIL.upper()) == (2, None)


def test_unknown_identifier_receives_equivalent_warnings(
    app, client
):
    """LOCK011: Unknown and registered identifiers share policy."""

    create_user(app)

    unknown = "unknown.lockout@example.com"

    for remaining in [4, 3, 2, 1, 0]:
        known_response = login(client, email=EMAIL)
        unknown_response = login(client, email=unknown)

        assert known_response.status_code == 200
        assert unknown_response.status_code == 200

        if remaining == 0:
            message = b"Maximum login attempts reached."
        elif remaining == 1:
            message = b"only 1 login attempt remaining"
        else:
            message = (
                f"{remaining} login attempts remaining".encode()
            )

        assert message in known_response.data
        assert message in unknown_response.data

    assert attempt_state(app, unknown)[0] == 5
    assert attempt_state(app, EMAIL)[0] == 5

    assert_not_authenticated(client)


@pytest.mark.parametrize("role", ["student", "staff", "admin"])
def test_lockout_applies_to_all_roles(app, client, role):
    """LOCK012: Privileged accounts cannot bypass lockout."""

    create_user(app, role=role)

    trigger_lockout(client)

    response = login(client, password=PASSWORD)

    assert b"Login temporarily locked." in response.data
    assert_not_authenticated(client)

    with app.app_context():
        user = User.query.filter_by(email=EMAIL).one()

        assert user.role == role
        assert user.status == "active"


@pytest.mark.parametrize(
    "status, message",
    [
        ("pending", b"Your account is awaiting staff approval."),
        ("rejected", b"Your account has not been approved."),
        ("inactive", b"Your account is not active.")
    ]
)
def test_account_restrictions_preserved(
    app, client, status, message
):
    """LOCK013: Counter reset does not override account status."""

    create_user(app, status=status)

    login(client)

    response = login(client, password=PASSWORD)

    assert response.status_code == 200
    assert message in response.data

    assert_not_authenticated(client)

    with app.app_context():
        user = User.query.filter_by(email=EMAIL).one()

        assert user.status == status


def test_missing_csrf_does_not_increment_counter(app, client):
    """LOCK014: CSRF rejection occurs before failure tracking."""

    create_user(app)

    response = client.post(
        "/login",
        data={
            "email": EMAIL,
            "password": WRONG_PASSWORD
        }
    )

    assert response.status_code == 400
    assert attempt_state(app) is None


def test_lockout_audit_events(app, client):
    """LOCK015: Record failures, lockout and blocked attempts."""

    create_user(app)

    trigger_lockout(client)
    login(client, password=PASSWORD)

    with app.app_context():
        assert AuditLog.query.filter_by(
            action="LOGIN_FAILURE",
            outcome="failure"
        ).count() == 5

        assert AuditLog.query.filter_by(
            action="LOGIN_LOCKED",
            outcome="denied"
        ).count() == 1

        assert AuditLog.query.filter_by(
            action="LOGIN_LOCKOUT_DENIED",
            outcome="denied"
        ).count() == 1


def test_lockout_records_exclude_raw_credentials(app, client):
    """LOCK016: Do not retain submitted credentials in tracking."""

    create_user(app)

    trigger_lockout(client)

    with app.app_context():
        attempt = LoginAttempt.query.one()

        assert len(attempt.identifier_key) == 64
        assert EMAIL not in attempt.identifier_key

        assert EMAIL not in repr(attempt)
        assert WRONG_PASSWORD not in repr(attempt)

        for event in AuditLog.query.all():
            details = event.details or ""

            assert EMAIL not in details
            assert PASSWORD not in details
            assert WRONG_PASSWORD not in details


def test_independent_account_counters(app, client):
    """LOCK017: One account's lockout does not lock another."""

    other_email = "other.lockout@example.com"

    create_user(app)
    create_user(app, email=other_email)

    trigger_lockout(client)

    response = login(
        client,
        email=other_email,
        password=PASSWORD
    )

    assert response.status_code == 302
    assert attempt_state(app, EMAIL)[0] == 5
    assert attempt_state(app, other_email) is None
