
import pytest

from test_case_assignment import (
    create_test_user,
    create_test_case,
    get_csrf_token,
    login_test_user,
    get_case_snapshot
)


@pytest.fixture
def case_environment(app):
    """Create isolated users and cases for staff security tests."""

    admin_id = create_test_user(app, role="admin")
    student_id = create_test_user(app)

    staff_id = create_test_user(
        app,
        role="staff",
        email="first-staff@example.com"
    )

    other_staff_id = create_test_user(
        app,
        role="staff",
        email="second-staff@example.com"
    )

    assigned_case = create_test_case(
        app,
        student_id,
        title="Assigned Academic Support",
        assigned_to=staff_id
    )

    other_case = create_test_case(
        app,
        student_id,
        title="Other Staff Confidential Case",
        assigned_to=other_staff_id
    )

    unassigned_case = create_test_case(
        app,
        student_id,
        title="Unassigned Confidential Case"
    )

    return {
        "admin_id": admin_id,
        "student_id": student_id,
        "staff_id": staff_id,
        "other_staff_id": other_staff_id,
        "assigned_case": assigned_case,
        "other_case": other_case,
        "unassigned_case": unassigned_case
    }


def test_staff_lists_only_assigned_cases(
    client, case_environment
):
    """CASE-059: Staff can list only their assigned cases."""

    login_test_user(client, "first-staff@example.com")

    response = client.get("/cases/staff")

    assert response.status_code == 200
    assert b"Assigned Academic Support" in response.data
    assert b"Other Staff Confidential Case" not in response.data
    assert b"Unassigned Confidential Case" not in response.data


def test_staff_can_view_assigned_case(
    client, case_environment
):
    """CASE-060: Staff can view their assigned case."""

    login_test_user(client, "first-staff@example.com")

    case_id = case_environment["assigned_case"]

    response = client.get(f"/cases/staff/{case_id}")

    assert response.status_code == 200
    assert b"Assigned Academic Support" in response.data


@pytest.mark.parametrize(
    "case_key",
    ["other_case", "unassigned_case"]
)
def test_staff_cannot_view_unauthorised_case(
    client, case_environment, case_key
):
    """CASE-061: Prevent staff object-level access violations."""

    login_test_user(client, "first-staff@example.com")

    case_id = case_environment[case_key]

    response = client.get(f"/cases/staff/{case_id}")

    missing = client.get("/cases/staff/999999")

    assert response.status_code == 404
    assert response.data == missing.data


@pytest.mark.parametrize(
    "email",
    [
        "assignment-admin@example.com",
        "assignment-student@example.com"
    ]
)
def test_non_staff_cannot_access_staff_views(
    client, case_environment, email
):
    """CASE-062: Staff views enforce role restrictions."""

    login_test_user(client, email)

    case_id = case_environment["assigned_case"]

    assert client.get("/cases/staff").status_code == 403

    assert client.get(
        f"/cases/staff/{case_id}"
    ).status_code == 403


def test_anonymous_staff_access_denied(
    client, case_environment
):
    """CASE-063: Anonymous users cannot access staff views."""

    case_id = case_environment["assigned_case"]

    for path in [
        "/cases/staff",
        f"/cases/staff/{case_id}"
    ]:
        response = client.get(path)

        assert response.status_code == 302
        assert "/login" in response.headers["Location"]


def test_staff_can_start_assigned_case(
    app, client, case_environment
):
    """CASE-064: Staff can transition open to in progress."""

    case_id = case_environment["assigned_case"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "first-staff@example.com")

    csrf_token = get_csrf_token(
        client, f"/cases/staff/{case_id}"
    )

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": "in_progress",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    assert response.headers["Location"] == (
        f"/cases/staff/{case_id}"
    )

    after = get_case_snapshot(app, case_id)

    assert after["status"] == "in_progress"
    assert after["updated_at"] >= before["updated_at"]

    for field in [
        "id", "student_id", "assigned_to",
        "title", "description", "created_at"
    ]:
        assert after[field] == before[field]


def test_staff_can_complete_case_lifecycle(
    app, client, case_environment
):
    """CASE-065: Staff can complete valid lifecycle transitions."""

    case_id = case_environment["assigned_case"]

    login_test_user(client, "first-staff@example.com")

    for requested_status in ["in_progress", "resolved"]:

        csrf_token = get_csrf_token(
            client, f"/cases/staff/{case_id}"
        )

        response = client.post(
            f"/cases/{case_id}/status",
            data={
                "status": requested_status,
                "csrf_token": csrf_token
            }
        )

        assert response.status_code == 302

        snapshot = get_case_snapshot(app, case_id)

        assert snapshot["status"] == requested_status


@pytest.mark.parametrize(
    "case_key",
    ["other_case", "unassigned_case"]
)
def test_staff_cannot_update_unauthorised_case(
    app, client, case_environment, case_key
):
    """CASE-066: Prevent unauthorised case status modification."""

    case_id = case_environment[case_key]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "first-staff@example.com")

    csrf_token = get_csrf_token(client, "/")

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": "in_progress",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 404
    assert get_case_snapshot(app, case_id) == before


def test_student_cannot_update_case_status(
    app, client, case_environment
):
    """CASE-067: Students cannot modify case lifecycle status."""

    case_id = case_environment["assigned_case"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-student@example.com")

    csrf_token = get_csrf_token(client, "/")

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": "in_progress",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 403
    assert get_case_snapshot(app, case_id) == before


def test_admin_can_update_case_status(
    app, client, case_environment
):
    """CASE-068: Administrators can update case status."""

    case_id = case_environment["assigned_case"]

    login_test_user(client, "assignment-admin@example.com")

    csrf_token = get_csrf_token(
        client, f"/admin/cases/{case_id}"
    )

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": "in_progress",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    assert response.headers["Location"] == (
        f"/admin/cases/{case_id}"
    )

    assert get_case_snapshot(
        app, case_id
    )["status"] == "in_progress"


def test_status_update_requires_csrf(
    app, client, case_environment
):
    """CASE-069: Status updates require CSRF protection."""

    case_id = case_environment["assigned_case"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "first-staff@example.com")

    response = client.post(
        f"/cases/{case_id}/status",
        data={"status": "in_progress"}
    )

    assert response.status_code == 400
    assert get_case_snapshot(app, case_id) == before


def test_status_update_rejects_get(
    app, client, case_environment
):
    """CASE-070: GET requests cannot modify case status."""

    case_id = case_environment["assigned_case"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "first-staff@example.com")

    response = client.get(f"/cases/{case_id}/status")

    assert response.status_code == 405
    assert get_case_snapshot(app, case_id) == before


@pytest.mark.parametrize(
    "requested_status",
    ["", "invalid", "open", "closed", "RESOLVED"]
)
def test_invalid_status_values_rejected(
    app, client, case_environment, requested_status
):
    """CASE-071: Reject unsupported lifecycle status values."""

    case_id = case_environment["assigned_case"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "first-staff@example.com")

    csrf_token = get_csrf_token(client, "/")

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": requested_status,
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 400
    assert get_case_snapshot(app, case_id) == before


def test_case_cannot_skip_lifecycle_stage(
    app, client, case_environment
):
    """CASE-072: Open cases cannot transition directly to resolved."""

    case_id = case_environment["assigned_case"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "first-staff@example.com")

    csrf_token = get_csrf_token(client, "/")

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": "resolved",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 409
    assert get_case_snapshot(app, case_id) == before


def test_resolved_case_cannot_be_reopened(
    app, client, case_environment
):
    """CASE-073: Resolved cases cannot restart their lifecycle."""

    case_id = create_test_case(
        app,
        case_environment["student_id"],
        assigned_to=case_environment["staff_id"],
        status="resolved"
    )

    before = get_case_snapshot(app, case_id)

    login_test_user(client, "first-staff@example.com")

    csrf_token = get_csrf_token(client, "/")

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": "in_progress",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 409
    assert get_case_snapshot(app, case_id) == before


def test_duplicate_status_transition_rejected(
    app, client, case_environment
):
    """CASE-074: Repeated lifecycle transitions are rejected."""

    case_id = create_test_case(
        app,
        case_environment["student_id"],
        assigned_to=case_environment["staff_id"],
        status="in_progress"
    )

    before = get_case_snapshot(app, case_id)

    login_test_user(client, "first-staff@example.com")

    csrf_token = get_csrf_token(client, "/")

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": "in_progress",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 409
    assert get_case_snapshot(app, case_id) == before


def test_status_update_prevents_mass_assignment(
    app, client, case_environment
):
    """CASE-075: Status updates cannot modify unrelated fields."""

    case_id = case_environment["assigned_case"]
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "first-staff@example.com")

    csrf_token = get_csrf_token(client, "/")

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": "in_progress",
            "student_id": case_environment["admin_id"],
            "assigned_to": case_environment["other_staff_id"],
            "title": "Manipulated title",
            "description": "Manipulated description",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    after = get_case_snapshot(app, case_id)

    assert after["status"] == "in_progress"

    for field in [
        "student_id", "assigned_to",
        "title", "description", "created_at"
    ]:
        assert after[field] == before[field]


def test_staff_case_details_escape_stored_html(
    app, client, case_environment
):
    """CASE-076: Staff views escape stored HTML."""

    payload = "<script>alert(1)</script>"

    case_id = create_test_case(
        app,
        case_environment["student_id"],
        title=payload,
        description=payload,
        assigned_to=case_environment["staff_id"]
    )

    login_test_user(client, "first-staff@example.com")

    response = client.get(f"/cases/staff/{case_id}")

    assert response.status_code == 200
    assert payload.encode() not in response.data
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in response.data


def test_staff_without_assignments_sees_no_cases(
    app, client, case_environment
):
    """CASE-077: Staff without assignments see no case data."""

    create_test_user(
        app,
        role="staff",
        email="unassigned-staff@example.com"
    )

    login_test_user(client, "unassigned-staff@example.com")

    response = client.get("/cases/staff")

    assert response.status_code == 200

    for title in [
        b"Assigned Academic Support",
        b"Other Staff Confidential Case",
        b"Unassigned Confidential Case"
    ]:
        assert title not in response.data
