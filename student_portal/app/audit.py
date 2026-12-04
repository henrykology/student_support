
from app import db
from app.models import AuditLog


ALLOWED_ACTIONS = frozenset({
    "LOGIN_SUCCESS",
    "LOGIN_FAILURE",
    "LOGIN_LOCKED",
    "LOGIN_LOCKOUT_DENIED",
    "LOGOUT",
    "STUDENT_REGISTERED",
    "STUDENT_APPROVED",
    "ADMIN_CREATED",
    "STAFF_CREATED",
    "CASE_CREATED",
    "CASE_ASSIGNED",
    "CASE_REASSIGNED",
    "CASE_STATUS_UPDATED",
    "CASE_DELETED",
    "ACCESS_DENIED"
})


ALLOWED_OUTCOMES = frozenset({
    "success",
    "failure",
    "denied"
})


ALLOWED_TARGET_TYPES = frozenset({
    "user",
    "support_case"
})


def record_audit(
    action,
    actor_id=None,
    target_type=None,
    target_id=None,
    outcome="success",
    details=None
):
    """
    Add a structured audit event to the current transaction.

    The caller controls transaction commit and rollback so that
    successful business operations and their audit events can
    be persisted atomically.

    Audit details should contain server-controlled metadata,
    never passwords, tokens or confidential case descriptions.
    """

    if action not in ALLOWED_ACTIONS:
        raise ValueError("Invalid audit action.")

    if outcome not in ALLOWED_OUTCOMES:
        raise ValueError("Invalid audit outcome.")

    if target_type is not None:
        if target_type not in ALLOWED_TARGET_TYPES:
            raise ValueError("Invalid audit target type.")

    if details is not None and len(details) > 255:
        raise ValueError("Audit details exceed the permitted length.")

    audit_event = AuditLog(
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        outcome=outcome,
        details=details
    )

    db.session.add(audit_event)

    return audit_event
