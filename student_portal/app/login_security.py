"""Persistent login throttling for the SQLite application."""

import hashlib
import hmac
import time

from flask import current_app
from sqlalchemy.dialects.sqlite import insert
from werkzeug.security import generate_password_hash, check_password_hash

from app import db
from app.models import LoginAttempt


# Perform password verification work for unknown identifiers too.
_DUMMY_PASSWORD_HASH = generate_password_hash(
    "DummyCredentialNotUsedForAuthentication"
)


def verify_unknown_password(password):
    """Reduce timing differences for unknown accounts."""
    check_password_hash(_DUMMY_PASSWORD_HASH, password)


def identifier_key(email):
    """Derive a keyed identifier without retaining the raw email."""

    secret = current_app.config["SECRET_KEY"]

    if isinstance(secret, str):
        secret = secret.encode("utf-8")

    return hmac.new(
        secret,
        email.strip().lower().encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


def get_attempt_state(email):
    """Obtain persistent state and serialise SQLite login updates."""

    key = identifier_key(email)

    statement = insert(LoginAttempt).values(
        identifier_key=key,
        failed_attempts=0
    ).on_conflict_do_nothing(
        index_elements=["identifier_key"]
    )

    # Acquire SQLite's write transaction before reading the counter.
    db.session.execute(statement)

    attempt = db.session.get(LoginAttempt, key)

    now = int(time.time())

    if (
        attempt.locked_until is not None
        and attempt.locked_until <= now
    ):
        attempt.failed_attempts = 0
        attempt.locked_until = None

    return attempt


def is_locked(attempt):
    """Determine whether the temporary lockout remains active."""

    return (
        attempt.locked_until is not None
        and attempt.locked_until > int(time.time())
    )


def register_failure(attempt):
    """Increment the failure counter and enforce the threshold."""

    maximum = current_app.config["LOGIN_MAX_ATTEMPTS"]

    attempt.failed_attempts = min(
        attempt.failed_attempts + 1,
        maximum
    )

    if attempt.failed_attempts >= maximum:
        attempt.locked_until = (
            int(time.time())
            + current_app.config["LOGIN_LOCKOUT_SECONDS"]
        )

    return maximum - attempt.failed_attempts


def reset_attempts(attempt):
    """Remove the counter after successful credential verification."""

    db.session.delete(attempt)
