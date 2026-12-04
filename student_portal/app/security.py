
from functools import wraps

from flask import abort
from flask_login import current_user, login_required


MAX_DATABASE_ID = 9223372036854775807


def validate_database_id(identifier, error_code=404):
    """Reject identifiers outside SQLite's supported integer range."""

    if (
        not isinstance(identifier, int)
        or not 1 <= identifier <= MAX_DATABASE_ID
    ):
        abort(error_code)

    return identifier


def role_required(*allowed_roles):
    """
    Restrict access to authenticated users with permitted roles.

    Returns HTTP 403 if the authenticated user's role
    is not included in allowed_roles.
    """

    def decorator(view_function):

        @wraps(view_function)
        @login_required
        def wrapped_view(*args, **kwargs):

            if current_user.role not in allowed_roles:

                from app import db
                from app.audit import record_audit

                record_audit(
                    action="ACCESS_DENIED",
                    actor_id=current_user.id,
                    outcome="denied",
                    details=(
                        "Role-based access denied for operation: "
                        f"{view_function.__name__}."
                    )
                )

                db.session.commit()

                abort(403)

            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator
