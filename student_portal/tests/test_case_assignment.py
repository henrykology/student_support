
import re

import pytest

from app import db
from app.models import User, SupportCase


TEST_PASSWORD = "SyntheticTestPassword123!"


def create_test_user(app, role="student", status="active", email=None):
    """Create a synthetic user in the isolated test database."""

    with app.app_context():
        user = User(
            full_name=f"Test {role.title()}",
            email=email or f"assignment-{role}@example.com",
            role=role,
            status=status
        )

        user.set_password(TEST_PASSWORD)

        db.session.add(user)
        db.session.commit()

        return user.id


def create_test_case(
    app,
    student_id,
    title="Academic Support Request",
    description="A synthetic support case for assignment security testing.",
    status="open",
    assigned_to=None
):
    """Create a synthetic support case for security testing."""

    with app.app_context():
        support_case = SupportCase(
            student_id=student_id,
            title=title,
            description=description,
            status=status,
            assigned_to=assigned_to
        )

        db.session.add(support_case)
        db.session.commit()

        return support_case.id


def get_csrf_token(client, path="/login"):
    """Retrieve a genuine CSRF token from an application form."""

    response = client.get(path)

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"',
        html
    )

    assert match is not None, "CSRF token not found in form."

    return match.group(1)


def login_test_user(client, email):
    """Authenticate a synthetic user through the real login endpoint."""

    csrf_token = get_csrf_token(client)

    response = client.post(
        "/login",
        data={
            "email": email,
            "password": TEST_PASSWORD,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/"

    return response


def get_case_snapshot(app, case_id):
    """Capture persisted case properties for integrity comparisons."""

    with app.app_context():
        support_case = db.session.get(SupportCase, case_id)

        assert support_case is not None

        return {
            "id": support_case.id,
            "student_id": support_case.student_id,
            "assigned_to": support_case.assigned_to,
            "title": support_case.title,
            "description": support_case.description,
            "status": support_case.status,
            "created_at": support_case.created_at,
            "updated_at": support_case.updated_at
        }


def test_admin_can_list_all_support_cases(app, client):
    """CASE-040: Administrators can view all submitted cases."""

    create_test_user(app, role="admin")
    student_one = create_test_user(
        app, email="student-one@example.com"
    )
    student_two = create_test_user(
        app, email="student-two@example.com"
    )

    create_test_case(
        app, student_one, title="First Student Support Case"
    )
    create_test_case(
        app, student_two, title="Second Student Support Case"
    )

    login_test_user(client, "assignment-admin@example.com")

    response = client.get("/admin/cases")

    assert response.status_code == 200
    assert b"First Student Support Case" in response.data
    assert b"Second Student Support Case" in response.data


def test_admin_can_view_case_details(app, client):
    """CASE-041: Administrators can review individual cases."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)

    case_id = create_test_case(
        app,
        student_id,
        title="Individual Support Request",
        description="Synthetic confidential case description."
    )

    login_test_user(client, "assignment-admin@example.com")

    response = client.get(f"/admin/cases/{case_id}")

    assert response.status_code == 200
    assert b"Individual Support Request" in response.data
    assert b"Synthetic confidential case description." in response.data


def test_anonymous_admin_case_access_denied(app, client):
    """CASE-042: Anonymous users cannot access administrator cases."""

    student_id = create_test_user(app)
    case_id = create_test_case(app, student_id)

    for path in [
        "/admin/cases",
        f"/admin/cases/{case_id}"
    ]:
        response = client.get(path)

        assert response.status_code == 302
        assert "/login" in response.headers["Location"]


@pytest.mark.parametrize("role", ["student", "staff"])
def test_non_admin_case_management_denied(app, client, role):
    """CASE-043/044: Non-administrators cannot manage cases."""

    create_test_user(
        app,
        role=role,
        email="unauthorised@example.com"
    )

    student_id = create_test_user(
        app, email="case-owner@example.com"
    )

    staff_id = create_test_user(
        app,
        role="staff",
        email="eligible-staff@example.com"
    )

    case_id = create_test_case(app, student_id)
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "unauthorised@example.com")

    assert client.get("/admin/cases").status_code == 403

    assert client.get(
        f"/admin/cases/{case_id}"
    ).status_code == 403

    csrf_token = get_csrf_token(client, "/")

    response = client.post(
        f"/admin/cases/{case_id}/assign",
        data={
            "staff_id": staff_id,
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 403
    assert get_case_snapshot(app, case_id) == before


def test_admin_nonexistent_case_returns_404(app, client):
    """CASE-045: Missing cases return HTTP 404."""

    create_test_user(app, role="admin")

    login_test_user(client, "assignment-admin@example.com")

    response = client.get("/admin/cases/999999")

    assert response.status_code == 404


def test_admin_can_assign_case(app, client):
    """CASE-046: Administrators can assign cases to active staff."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)
    staff_id = create_test_user(app, role="staff")

    case_id = create_test_case(app, student_id)
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    path = f"/admin/cases/{case_id}"
    csrf_token = get_csrf_token(client, path)

    response = client.post(
        f"{path}/assign",
        data={
            "staff_id": staff_id,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 302
    assert response.headers["Location"] == path

    after = get_case_snapshot(app, case_id)

    assert after["assigned_to"] == staff_id
    assert after["updated_at"] >= before["updated_at"]

    for field in [
        "id", "student_id", "title",
        "description", "status", "created_at"
    ]:
        assert after[field] == before[field]


def test_assignment_requires_csrf(app, client):
    """CASE-047: Assignment requires a valid CSRF token."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)
    staff_id = create_test_user(app, role="staff")

    case_id = create_test_case(app, student_id)
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    response = client.post(
        f"/admin/cases/{case_id}/assign",
        data={"staff_id": staff_id}
    )

    assert response.status_code == 400
    assert get_case_snapshot(app, case_id) == before


def test_assignment_get_method_rejected(app, client):
    """CASE-048: GET requests cannot modify assignments."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)
    case_id = create_test_case(app, student_id)

    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    response = client.get(
        f"/admin/cases/{case_id}/assign"
    )

    assert response.status_code == 405
    assert get_case_snapshot(app, case_id) == before


@pytest.mark.parametrize(
    "invalid_id",
    ["", "invalid", "0", "-1", "9223372036854775808"]
)
def test_assignment_rejects_invalid_staff_identifiers(
    app, client, invalid_id
):
    """CASE-049: Invalid staff identifiers are rejected."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)
    case_id = create_test_case(app, student_id)

    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    path = f"/admin/cases/{case_id}"
    csrf_token = get_csrf_token(client, path)

    response = client.post(
        f"{path}/assign",
        data={
            "staff_id": invalid_id,
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 400
    assert get_case_snapshot(app, case_id) == before


def test_assignment_rejects_nonexistent_staff(app, client):
    """CASE-050: Nonexistent staff accounts cannot be assigned."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)
    case_id = create_test_case(app, student_id)

    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    path = f"/admin/cases/{case_id}"
    csrf_token = get_csrf_token(client, path)

    response = client.post(
        f"{path}/assign",
        data={
            "staff_id": 999999,
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 404
    assert get_case_snapshot(app, case_id) == before


@pytest.mark.parametrize(
    "role,status",
    [
        ("student", "active"),
        ("admin", "active"),
        ("staff", "inactive"),
        ("staff", "pending"),
        ("staff", "rejected")
    ]
)
def test_assignment_rejects_ineligible_accounts(
    app, client, role, status
):
    """CASE-051/052: Only active staff can receive assignments."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)

    ineligible_id = create_test_user(
        app,
        role=role,
        status=status,
        email="ineligible@example.com"
    )

    case_id = create_test_case(app, student_id)
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    path = f"/admin/cases/{case_id}"
    csrf_token = get_csrf_token(client, path)

    response = client.post(
        f"{path}/assign",
        data={
            "staff_id": ineligible_id,
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 409
    assert get_case_snapshot(app, case_id) == before


def test_resolved_case_cannot_be_assigned(app, client):
    """CASE-053: Resolved cases cannot be assigned."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)
    staff_id = create_test_user(app, role="staff")

    case_id = create_test_case(
        app, student_id, status="resolved"
    )

    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    path = f"/admin/cases/{case_id}"
    csrf_token = get_csrf_token(client, "/")

    response = client.post(
        f"{path}/assign",
        data={
            "staff_id": staff_id,
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 409
    assert get_case_snapshot(app, case_id) == before


def test_duplicate_assignment_preserves_case(app, client):
    """CASE-054: Repeated assignment does not modify the case."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)
    staff_id = create_test_user(app, role="staff")

    case_id = create_test_case(
        app, student_id, assigned_to=staff_id
    )

    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    path = f"/admin/cases/{case_id}"
    csrf_token = get_csrf_token(client, path)

    response = client.post(
        f"{path}/assign",
        data={
            "staff_id": staff_id,
            "csrf_token": csrf_token
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"already assigned" in response.data
    assert get_case_snapshot(app, case_id) == before


def test_admin_can_reassign_unresolved_case(app, client):
    """CASE-055: Unresolved cases can be reassigned."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)

    first_staff = create_test_user(
        app, role="staff", email="first-staff@example.com"
    )

    second_staff = create_test_user(
        app, role="staff", email="second-staff@example.com"
    )

    case_id = create_test_case(
        app,
        student_id,
        assigned_to=first_staff,
        status="in_progress"
    )

    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    path = f"/admin/cases/{case_id}"
    csrf_token = get_csrf_token(client, path)

    response = client.post(
        f"{path}/assign",
        data={
            "staff_id": second_staff,
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    after = get_case_snapshot(app, case_id)

    assert after["assigned_to"] == second_staff
    assert after["status"] == before["status"]
    assert after["student_id"] == before["student_id"]


def test_assignment_prevents_mass_assignment(app, client):
    """CASE-056: Assignment cannot modify unrelated case fields."""

    admin_id = create_test_user(app, role="admin")
    student_id = create_test_user(app)
    staff_id = create_test_user(app, role="staff")

    case_id = create_test_case(app, student_id)
    before = get_case_snapshot(app, case_id)

    login_test_user(client, "assignment-admin@example.com")

    path = f"/admin/cases/{case_id}"
    csrf_token = get_csrf_token(client, path)

    response = client.post(
        f"{path}/assign",
        data={
            "staff_id": staff_id,
            "student_id": admin_id,
            "status": "resolved",
            "title": "Manipulated title",
            "description": "Manipulated description",
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    after = get_case_snapshot(app, case_id)

    assert after["assigned_to"] == staff_id

    for field in [
        "student_id", "status", "title", "description"
    ]:
        assert after[field] == before[field]


def test_admin_case_details_escape_stored_html(app, client):
    """CASE-057: Stored HTML is escaped in administrator views."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)

    payload = "<script>alert(1)</script>"

    case_id = create_test_case(
        app,
        student_id,
        title=payload,
        description=payload
    )

    login_test_user(client, "assignment-admin@example.com")

    response = client.get(f"/admin/cases/{case_id}")

    assert response.status_code == 200
    assert payload.encode() not in response.data
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in response.data


def test_assignment_dropdown_excludes_ineligible_users(app, client):
    """CASE-058: Assignment choices contain only active staff."""

    create_test_user(app, role="admin")
    student_id = create_test_user(app)

    eligible_id = create_test_user(
        app,
        role="staff",
        email="eligible@example.com"
    )

    ineligible_id = create_test_user(
        app,
        role="staff",
        status="inactive",
        email="inactive@example.com"
    )

    case_id = create_test_case(app, student_id)

    login_test_user(client, "assignment-admin@example.com")

    response = client.get(f"/admin/cases/{case_id}")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    option_values = re.findall(
        r'<option\b[^>]*\bvalue="([^"]*)"',
        html
    )

    assert str(eligible_id) in option_values
    assert str(ineligible_id) not in option_values
    assert str(student_id) not in option_values
