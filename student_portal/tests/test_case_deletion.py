import pytest

from app import db
from app.models import SupportCase, AuditLog
from app.audit import record_audit

from test_case_assignment import (
    create_test_user,
    create_test_case,
    get_csrf_token,
    login_test_user,
    get_case_snapshot
)


@pytest.fixture
def deletion_data(app):
    """Prepare isolated synthetic records for deletion testing."""

    admin_id = create_test_user(app, role="admin")
    student_id = create_test_user(app, role="student")
    staff_id = create_test_user(app, role="staff")

    resolved_id = create_test_case(
        app,
        student_id,
        title="Resolved Deletion Test Case",
        description="Synthetic confidential deletion test information.",
        status="resolved",
        assigned_to=staff_id
    )

    open_id = create_test_case(
        app,
        student_id,
        title="Open Deletion Test Case"
    )

    progress_id = create_test_case(
        app,
        student_id,
        title="In Progress Deletion Test Case",
        status="in_progress",
        assigned_to=staff_id
    )

    return {
        "admin_id": admin_id,
        "student_id": student_id,
        "staff_id": staff_id,
        "resolved_id": resolved_id,
        "open_id": open_id,
        "progress_id": progress_id
    }


def deletion_event_count(app):
    with app.app_context():
        return AuditLog.query.filter_by(
            action="CASE_DELETED"
        ).count()


def submit_deletion(client, case_id, confirmation="DELETE"):
    csrf_token = get_csrf_token(client, "/")

    return client.post(
        f"/admin/cases/{case_id}/delete",
        data={
            "confirm_delete": confirmation,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )


def test_admin_can_delete_resolved_case(
    app, client, deletion_data
):
    """DEL-001: Authorised deletion removes only the selected case."""

    case_id = deletion_data["resolved_id"]
    open_before = get_case_snapshot(
        app, deletion_data["open_id"]
    )
    progress_before = get_case_snapshot(
        app, deletion_data["progress_id"]
    )

    login_test_user(client, "assignment-admin@example.com")

    response = submit_deletion(client, case_id)

    assert response.status_code == 302
    assert response.headers["Location"] == "/admin/cases"

    with app.app_context():
        assert db.session.get(SupportCase, case_id) is None

    assert get_case_snapshot(
        app, deletion_data["open_id"]
    ) == open_before

    assert get_case_snapshot(
        app, deletion_data["progress_id"]
    ) == progress_before


def test_deletion_records_audit_event(
    app, client, deletion_data
):
    """DEL-002: Successful deletion records controlled audit metadata."""

    login_test_user(client, "assignment-admin@example.com")

    case_id = deletion_data["resolved_id"]

    assert submit_deletion(client, case_id).status_code == 302

    with app.app_context():
        event = AuditLog.query.filter_by(
            action="CASE_DELETED",
            target_id=case_id
        ).one()

        assert event.actor_id == deletion_data["admin_id"]
        assert event.target_type == "support_case"
        assert event.outcome == "success"
        assert event.created_at is not None

        assert "Synthetic confidential" not in event.details
        assert "Resolved Deletion Test Case" not in event.details


@pytest.mark.parametrize("role", ["student", "staff"])
def test_non_admin_deletion_denied(
    app, client, deletion_data, role
):
    """DEL-003: Students and staff cannot delete cases."""

    case_id = deletion_data["resolved_id"]
    before = get_case_snapshot(app, case_id)

    login_test_user(
        client, f"assignment-{role}@example.com"
    )

    response = submit_deletion(client, case_id)

    assert response.status_code == 403
    assert get_case_snapshot(app, case_id) == before
    assert deletion_event_count(app) == 0


def test_anonymous_deletion_denied(
    app, client, deletion_data
):
    """DEL-004: Anonymous requests cannot delete cases."""

    case_id = deletion_data["resolved_id"]
    before = get_case_snapshot(app, case_id)

    csrf_token = get_csrf_token(client)

    response = client.post(
        f"/admin/cases/{case_id}/delete",
        data={
            "confirm_delete": "DELETE",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
    assert get_case_snapshot(app, case_id) == before
    assert deletion_event_count(app) == 0


@pytest.mark.parametrize("csrf_value", [None, "invalid-token"])
def test_deletion_requires_valid_csrf(
    app, client, deletion_data, csrf_value
):
    """DEL-005: Missing and invalid CSRF tokens are rejected."""

    case_id = deletion_data["resolved_id"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    data = {"confirm_delete": "DELETE"}

    if csrf_value is not None:
        data["csrf_token"] = csrf_value

    response = client.post(
        f"/admin/cases/{case_id}/delete",
        data=data
    )

    assert response.status_code == 400
    assert get_case_snapshot(app, case_id) == before
    assert deletion_event_count(app) == 0


def test_deletion_get_method_rejected(
    app, client, deletion_data
):
    """DEL-006: GET requests cannot delete cases."""

    case_id = deletion_data["resolved_id"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    response = client.get(
        f"/admin/cases/{case_id}/delete"
    )

    assert response.status_code == 405
    assert get_case_snapshot(app, case_id) == before
    assert deletion_event_count(app) == 0


@pytest.mark.parametrize("key", ["open_id", "progress_id"])
def test_unresolved_cases_cannot_be_deleted(
    app, client, deletion_data, key
):
    """DEL-007: Unresolved cases remain protected."""

    case_id = deletion_data[key]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    response = submit_deletion(client, case_id)

    assert response.status_code == 409
    assert get_case_snapshot(app, case_id) == before
    assert deletion_event_count(app) == 0


@pytest.mark.parametrize(
    "confirmation",
    ["", "delete", "YES", "DELETE "]
)
def test_deletion_requires_exact_confirmation(
    app, client, deletion_data, confirmation
):
    """DEL-008: Incorrect confirmation prevents deletion."""

    case_id = deletion_data["resolved_id"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    response = submit_deletion(
        client, case_id, confirmation
    )

    assert response.status_code == 400
    assert get_case_snapshot(app, case_id) == before
    assert deletion_event_count(app) == 0


@pytest.mark.parametrize(
    "case_id",
    [0, 999999, 9223372036854775808]
)
def test_invalid_deletion_identifiers(
    app, client, deletion_data, case_id
):
    """DEL-009: Invalid and nonexistent identifiers are rejected."""

    login_test_user(client, "assignment-admin@example.com")

    response = submit_deletion(client, case_id)

    assert response.status_code == 404
    assert deletion_event_count(app) == 0


def test_deletion_preserves_existing_audit_history(
    app, client, deletion_data
):
    """DEL-010: Historical audit records survive case deletion."""

    case_id = deletion_data["resolved_id"]

    with app.app_context():
        event = record_audit(
            action="CASE_CREATED",
            actor_id=deletion_data["student_id"],
            target_type="support_case",
            target_id=case_id,
            details="Synthetic historical creation event."
        )

        db.session.commit()
        event_id = event.id

    login_test_user(client, "assignment-admin@example.com")

    assert submit_deletion(client, case_id).status_code == 302

    with app.app_context():
        assert db.session.get(AuditLog, event_id) is not None
        assert db.session.get(SupportCase, case_id) is None


def test_duplicate_deletion_rejected(
    app, client, deletion_data
):
    """DEL-011: Repeated deletion does not create duplicate events."""

    case_id = deletion_data["resolved_id"]

    login_test_user(client, "assignment-admin@example.com")

    assert submit_deletion(client, case_id).status_code == 302
    assert submit_deletion(client, case_id).status_code == 404
    assert deletion_event_count(app) == 1


def test_audit_failure_rolls_back_deletion(
    app, client, deletion_data, monkeypatch
):
    """DEL-012: Audit failure must not leave an unaudited deletion."""

    case_id = deletion_data["resolved_id"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    def simulated_audit_failure(*args, **kwargs):
        raise RuntimeError("Simulated audit failure")

    monkeypatch.setattr(
        "app.routes.admin.record_audit",
        simulated_audit_failure
    )

    with pytest.raises(RuntimeError, match="Simulated audit failure"):
        submit_deletion(client, case_id)

    assert get_case_snapshot(app, case_id) == before
    assert deletion_event_count(app) == 0


def test_deleted_case_identifier_not_reused(
    app, client, deletion_data
):
    """DEL-013: New application cases do not reuse deleted IDs."""

    with app.app_context():
        case = SupportCase(
            student_id=deletion_data["student_id"],
            title="Highest Identifier Test Case",
            description="Synthetic case for identifier allocation testing.",
            status="resolved"
        )

        db.session.add(case)
        db.session.commit()
        deleted_id = case.id

    login_test_user(client, "assignment-admin@example.com")

    assert submit_deletion(
        client, deleted_id
    ).status_code == 302

    # Use the real CSRF-protected logout operation.
    csrf_token = get_csrf_token(client, "/")

    assert client.post(
        "/logout",
        data={"csrf_token": csrf_token}
    ).status_code == 302

    login_test_user(client, "assignment-student@example.com")

    csrf_token = get_csrf_token(client, "/cases/create")

    response = client.post(
        "/cases/create",
        data={
            "title": "New Identifier Test Case",
            "description": "Synthetic replacement support case.",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    with app.app_context():
        new_case = SupportCase.query.filter_by(
            title="New Identifier Test Case"
        ).one()

        assert new_case.id > deleted_id


def test_deletion_interface_only_for_resolved_cases(
    app, client, deletion_data
):
    """DEL-014: Deletion controls appear only for resolved cases."""

    login_test_user(client, "assignment-admin@example.com")

    resolved = client.get(
        f"/admin/cases/{deletion_data['resolved_id']}"
    )

    unresolved = client.get(
        f"/admin/cases/{deletion_data['open_id']}"
    )

    assert resolved.status_code == 200
    assert unresolved.status_code == 200

    assert b'name="confirm_delete"' in resolved.data
    assert b'name="confirm_delete"' not in unresolved.data


@pytest.mark.parametrize("role", ["student", "staff"])
def test_deleted_case_no_longer_accessible(
    app, client, deletion_data, role
):
    """DEL-015: Deleted cases cannot be retrieved by former users."""

    case_id = deletion_data["resolved_id"]

    login_test_user(client, "assignment-admin@example.com")

    assert submit_deletion(client, case_id).status_code == 302

    csrf_token = get_csrf_token(client, "/")

    client.post(
        "/logout",
        data={"csrf_token": csrf_token}
    )

    login_test_user(
        client, f"assignment-{role}@example.com"
    )

    path = (
        f"/cases/{case_id}"
        if role == "student"
        else f"/cases/staff/{case_id}"
    )

    assert client.get(path).status_code == 404
