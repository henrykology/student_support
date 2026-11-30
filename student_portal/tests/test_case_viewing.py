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
            email=email or f"viewing-{role}@example.com",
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
    description="A synthetic support case for security testing.",
    status="open",
    assigned_to=None
):
    """Create a synthetic support case in the isolated test database."""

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
    """Extract a genuine CSRF token from an application form."""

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
    """Authenticate a synthetic user through the real login route."""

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


def test_authenticated_student_can_list_own_cases(app, client):
    """CASE-025: Verify authenticated student case listing."""

    # Arrange: create an active student.
    student_id = create_test_user(
        app,
        role="student",
        status="active"
    )

    first_case_id = create_test_case(
        app,
        student_id=student_id,
        title="Academic Support Request",
        description="Confidential academic support description.",
        status="open"
    )

    second_case_id = create_test_case(
        app,
        student_id=student_id,
        title="Coursework Guidance Request",
        description="Confidential coursework guidance description.",
        status="in_progress"
    )

    login_test_user(client, "viewing-student@example.com")

    # Verify that the authenticated session belongs to the student.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Act: request the student's case listing.
    response = client.get("/cases/")

    # Assert: the listing is successfully displayed.
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "My Support Cases" in html

    # Verify that both owned cases are displayed.
    assert "Academic Support Request" in html
    assert "Coursework Guidance Request" in html

    # Verify that links point to the correct case detail pages.
    assert f'href="/cases/{first_case_id}"' in html
    assert f'href="/cases/{second_case_id}"' in html

    # Verify that case statuses are displayed.
    assert "Open" in html
    assert "In Progress" in html

    # Verify data minimisation in the listing.
    assert "Confidential academic support description." not in html
    assert "Confidential coursework guidance description." not in html

    # Verify newest-first ordering.
    assert html.index("Coursework Guidance Request") < html.index(
        "Academic Support Request"
    )

    # Verify that retrieval did not create or delete cases.
    with app.app_context():
        assert SupportCase.query.count() == 2

        assert SupportCase.query.filter_by(
            student_id=student_id
        ).count() == 2


def test_student_listing_excludes_other_students_cases(app, client):
    """CASE-026: Enforce cross-account case listing isolation."""

    # Arrange: create two independent student accounts.
    student_id = create_test_user(
        app,
        email="listing-student@example.com"
    )

    other_student_id = create_test_user(
        app,
        email="other-student@example.com"
    )

    assert student_id != other_student_id

    own_case_id = create_test_case(
        app,
        student_id=student_id,
        title="My Academic Support Request",
        description="My confidential support information."
    )

    other_case_id = create_test_case(
        app,
        student_id=other_student_id,
        title="Other Student Confidential Case",
        description="Another student's confidential information."
    )

    assert own_case_id != other_case_id

    login_test_user(client, "listing-student@example.com")

    # Verify the authenticated student's identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Act: request the normal listing and attempt ownership manipulation.
    for path in (
        "/cases/",
        f"/cases/?student_id={other_student_id}"
    ):
        response = client.get(path)

        # Assert: legitimate listing access remains available.
        assert response.status_code == 200

        html = response.get_data(as_text=True)

        # Verify that the student's own case is displayed.
        assert "My Academic Support Request" in html
        assert f'href="/cases/{own_case_id}"' in html

        # Verify that another student's case is not disclosed.
        assert "Other Student Confidential Case" not in html
        assert "Another student" not in html
        assert f'href="/cases/{other_case_id}"' not in html

    # Verify that both database records remain present.
    with app.app_context():
        assert SupportCase.query.count() == 2

        assert SupportCase.query.filter_by(
            id=own_case_id,
            student_id=student_id
        ).count() == 1

        assert SupportCase.query.filter_by(
            id=other_case_id,
            student_id=other_student_id
        ).count() == 1


def test_student_without_cases_receives_empty_listing(app, client):
    """CASE-027: Verify secure empty case listing behaviour."""

    # Arrange: create two independent student accounts.
    student_id = create_test_user(
        app,
        email="empty-student@example.com"
    )

    other_student_id = create_test_user(
        app,
        email="existing-student@example.com"
    )

    assert student_id != other_student_id

    # Create a case belonging only to the other student.
    other_case_id = create_test_case(
        app,
        student_id=other_student_id,
        title="Confidential Existing Support Case",
        description="Confidential information belonging to another student."
    )

    login_test_user(client, "empty-student@example.com")

    # Verify the authenticated student's identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Act: request the authenticated student's case listing.
    response = client.get("/cases/")

    # Assert: the page loads successfully.
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "My Support Cases" in html

    assert (
        "You have not submitted any support cases yet."
        in html
    )

    # Verify that another student's information is not disclosed.
    assert "Confidential Existing Support Case" not in html

    assert (
        "Confidential information belonging to another student."
        not in html
    )

    assert f'href="/cases/{other_case_id}"' not in html

    # Verify that case creation remains available.
    assert 'href="/cases/create"' in html

    # Verify that database records remain unchanged in count and ownership.
    with app.app_context():
        assert SupportCase.query.count() == 1

        assert SupportCase.query.filter_by(
            student_id=student_id
        ).count() == 0

        assert SupportCase.query.filter_by(
            id=other_case_id,
            student_id=other_student_id
        ).count() == 1


def test_authenticated_student_can_view_own_case(app, client):
    """CASE-028: Verify authorised individual case viewing."""

    # Arrange: create an active student.
    student_id = create_test_user(
        app,
        email="case-owner@example.com"
    )

    title = "Academic Guidance Request"

    description = (
        "Confidential academic guidance information "
        "belonging to the authenticated student."
    )

    case_id = create_test_case(
        app,
        student_id=student_id,
        title=title,
        description=description,
        status="in_progress"
    )

    login_test_user(client, "case-owner@example.com")

    # Verify the authenticated student's identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Act: request the owned support case.
    response = client.get(f"/cases/{case_id}")

    # Assert: authorised access is successful.
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "Support Case Details" in html

    # Verify that the correct case information is displayed.
    assert f"<dd>{case_id}</dd>" in html
    assert title in html
    assert description in html
    assert "In Progress" in html

    # Verify that timestamp fields are displayed.
    assert "Created At (UTC)" in html
    assert "Last Updated (UTC)" in html

    # Verify navigation back to the student's listing.
    assert 'href="/cases/"' in html
    assert "Return to My Support Cases" in html

    # Verify that the database record remains present.
    with app.app_context():
        assert SupportCase.query.count() == 1

        support_case = SupportCase.query.one()

        assert support_case.id == case_id
        assert support_case.student_id == student_id
        assert support_case.title == title
        assert support_case.description == description
        assert support_case.status == "in_progress"
        assert support_case.assigned_to is None


def test_student_cannot_view_another_students_case(app, client):
    """CASE-029: Prevent cross-account IDOR attacks."""

    # Arrange: create two independent active student accounts.
    attacker_id = create_test_user(
        app,
        email="idor-attacker@example.com"
    )

    target_id = create_test_user(
        app,
        email="idor-target@example.com"
    )

    assert attacker_id != target_id

    own_case_id = create_test_case(
        app,
        student_id=attacker_id,
        title="Authorised Student Support Case",
        description="Support information belonging to the authenticated student."
    )

    target_title = "Confidential Target Student Case"

    target_description = (
        "Private support information that must not "
        "be disclosed to another student."
    )

    target_case_id = create_test_case(
        app,
        student_id=target_id,
        title=target_title,
        description=target_description
    )

    assert own_case_id != target_case_id

    # Authenticate only the attacking student.
    login_test_user(client, "idor-attacker@example.com")

    with client.session_transaction() as session:
        assert session.get("_user_id") == str(attacker_id)

    # Establish that legitimate case access works.
    own_response = client.get(f"/cases/{own_case_id}")

    assert own_response.status_code == 200

    assert (
        "Authorised Student Support Case"
        in own_response.get_data(as_text=True)
    )

    # Act: manipulate the case identifier to target another student.
    response = client.get(f"/cases/{target_case_id}")

    # Assert: unauthorised object access is rejected.
    assert response.status_code == 404

    html = response.get_data(as_text=True)

    # Verify that confidential information is not disclosed.
    assert target_title not in html
    assert target_description not in html
    assert "Support Case Details" not in html

    # Attempt to bypass ownership using a query parameter.
    manipulated_response = client.get(
        f"/cases/{target_case_id}?student_id={target_id}"
    )

    assert manipulated_response.status_code == 404

    manipulated_html = manipulated_response.get_data(as_text=True)

    assert target_title not in manipulated_html
    assert target_description not in manipulated_html

    # Compare the response with a nonexistent case.
    nonexistent_response = client.get("/cases/999999")

    assert nonexistent_response.status_code == 404

    assert response.get_data() == nonexistent_response.get_data()

    # Verify that both cases remain intact.
    with app.app_context():
        assert SupportCase.query.count() == 2

        target_case = db.session.get(
            SupportCase,
            target_case_id
        )

        assert target_case is not None
        assert target_case.student_id == target_id
        assert target_case.title == target_title
        assert target_case.description == target_description
        assert target_case.status == "open"
        assert target_case.assigned_to is None

        assert SupportCase.query.filter_by(
            id=own_case_id,
            student_id=attacker_id
        ).count() == 1


def test_nonexistent_case_returns_secure_404(app, client):
    """CASE-030: Verify secure handling of nonexistent case identifiers."""

    # Arrange: create an active student and an existing case.
    student_id = create_test_user(
        app,
        email="missing-case@example.com"
    )

    existing_case_id = create_test_case(
        app,
        student_id=student_id,
        title="Existing Confidential Support Case",
        description="Private information in an existing support case."
    )

    nonexistent_case_id = 999999

    # Confirm that the requested identifier does not exist.
    with app.app_context():
        assert db.session.get(
            SupportCase,
            nonexistent_case_id
        ) is None

    login_test_user(client, "missing-case@example.com")

    # Verify authenticated identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Act: request a nonexistent support case.
    response = client.get(f"/cases/{nonexistent_case_id}")

    # Assert: controlled error response.
    assert response.status_code == 404

    html = response.get_data(as_text=True)

    assert "Not Found" in html

    # Verify that internal application details are not exposed.
    assert "Traceback" not in html
    assert "SQLAlchemy" not in html
    assert "sqlite3" not in html
    assert "OperationalError" not in html
    assert "SECRET_KEY" not in html

    # Verify that existing confidential information is not disclosed.
    assert "Existing Confidential Support Case" not in html
    assert "Private information in an existing support case." not in html
    assert "Support Case Details" not in html

    # Verify that legitimate access remains available.
    valid_response = client.get(f"/cases/{existing_case_id}")

    assert valid_response.status_code == 200

    # Verify database record count and ownership.
    with app.app_context():
        assert SupportCase.query.count() == 1

        existing_case = db.session.get(
            SupportCase,
            existing_case_id
        )

        assert existing_case is not None
        assert existing_case.student_id == student_id
        assert existing_case.status == "open"


def test_unauthenticated_user_cannot_view_cases(app, client):
    """CASE-031: Prevent unauthenticated support case access."""

    # Arrange: create an active student.
    student_id = create_test_user(
        app,
        email="protected-student@example.com"
    )

    title = "Protected Confidential Support Case"

    description = (
        "Private student support information requiring authentication."
    )

    case_id = create_test_case(
        app,
        student_id=student_id,
        title=title,
        description=description
    )

    # Confirm that no user is authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") is None

    # Act: attempt to access both protected endpoints.
    for path in (
        "/cases/",
        f"/cases/{case_id}"
    ):
        response = client.get(
            path,
            follow_redirects=False
        )

        # Assert: authentication is required.
        assert response.status_code == 302

        assert response.headers["Location"].startswith(
            "/login?next="
        )

        html = response.get_data(as_text=True)

        # Verify that confidential information is not disclosed.
        assert title not in html
        assert description not in html
        assert "Support Case Details" not in html
        assert "My Support Cases" not in html

        # Verify that following the redirect displays the login page.
        login_response = client.get(
            response.headers["Location"]
        )

        assert login_response.status_code == 200

        login_html = login_response.get_data(as_text=True)

        assert title not in login_html
        assert description not in login_html

    # Verify that unauthorised requests did not authenticate the visitor.
    with client.session_transaction() as session:
        assert session.get("_user_id") is None

    # Verify database record preservation.
    with app.app_context():
        assert SupportCase.query.count() == 1

        support_case = db.session.get(
            SupportCase,
            case_id
        )

        assert support_case is not None
        assert support_case.student_id == student_id
        assert support_case.title == title
        assert support_case.description == description
        assert support_case.status == "open"
        assert support_case.assigned_to is None


def test_admin_cannot_access_student_case_viewing_routes(app, client):
    """CASE-032: Enforce administrator restrictions on student routes."""

    # Arrange: create an active administrator and student.
    admin_id = create_test_user(
        app,
        role="admin",
        email="viewing-admin@example.com"
    )

    student_id = create_test_user(
        app,
        role="student",
        email="admin-test-student@example.com"
    )

    assert admin_id != student_id

    title = "Confidential Student Support Case"

    description = (
        "Private student information protected by role-based access control."
    )

    case_id = create_test_case(
        app,
        student_id=student_id,
        title=title,
        description=description
    )

    # Authenticate the administrator.
    login_test_user(client, "viewing-admin@example.com")

    # Verify the authenticated administrator's identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)

    # Confirm that legitimate administrator access works.
    admin_response = client.get("/admin")

    assert admin_response.status_code == 200

    # Act: attempt to access student-specific endpoints.
    for path in (
        "/cases/",
        f"/cases/{case_id}"
    ):
        response = client.get(path)

        # Assert: access is denied by role-based authorisation.
        assert response.status_code == 403

        html = response.get_data(as_text=True)

        # Verify that confidential information is not disclosed.
        assert title not in html
        assert description not in html
        assert "Support Case Details" not in html
        assert "My Support Cases" not in html

    # Verify that the administrator's session remains unchanged.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)

    # Verify database record integrity.
    with app.app_context():
        assert SupportCase.query.count() == 1

        support_case = db.session.get(
            SupportCase,
            case_id
        )

        assert support_case is not None
        assert support_case.student_id == student_id
        assert support_case.title == title
        assert support_case.description == description
        assert support_case.status == "open"
        assert support_case.assigned_to is None


def test_staff_cannot_access_student_case_viewing_routes(app, client):
    """CASE-033: Enforce staff restrictions on student routes."""

    # Arrange: create an active staff member and student.
    staff_id = create_test_user(
        app,
        role="staff",
        email="viewing-staff@example.com"
    )

    student_id = create_test_user(
        app,
        role="student",
        email="staff-test-student@example.com"
    )

    assert staff_id != student_id

    title = "Confidential Assigned Support Case"

    description = (
        "Private student information assigned to a staff member."
    )

    # Create a support case assigned to the staff member.
    case_id = create_test_case(
        app,
        student_id=student_id,
        title=title,
        description=description,
        status="in_progress",
        assigned_to=staff_id
    )

    # Authenticate the staff member.
    login_test_user(client, "viewing-staff@example.com")

    # Verify the authenticated staff member's identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(staff_id)

    # Confirm that the authenticated home page is accessible.
    home_response = client.get("/")

    assert home_response.status_code == 200

    # Act: attempt to access student-specific endpoints.
    for path in (
        "/cases/",
        f"/cases/{case_id}"
    ):
        response = client.get(path)

        # Assert: student-specific access is denied.
        assert response.status_code == 403

        html = response.get_data(as_text=True)

        # Verify that confidential information is not disclosed.
        assert title not in html
        assert description not in html
        assert "Support Case Details" not in html
        assert "My Support Cases" not in html

    # Verify that the staff session remains unchanged.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(staff_id)

    # Verify database record integrity.
    with app.app_context():
        assert SupportCase.query.count() == 1

        support_case = db.session.get(
            SupportCase,
            case_id
        )

        assert support_case is not None
        assert support_case.student_id == student_id
        assert support_case.assigned_to == staff_id
        assert support_case.title == title
        assert support_case.description == description
        assert support_case.status == "in_progress"


def test_stored_xss_payloads_are_safely_escaped(app, client):
    """CASE-034: Verify safe rendering of stored XSS payloads."""

    # Arrange: create an active student.
    student_id = create_test_user(
        app,
        email="stored-xss@example.com"
    )

    title_payload = "<script>alert(1)</script>"

    description_payload = (
        '<img src=x onerror="alert(2)">'
    )

    login_test_user(client, "stored-xss@example.com")

    # Verify the authenticated student's identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Obtain a genuine CSRF token from the case creation form.
    csrf_token = get_csrf_token(
        client,
        "/cases/create"
    )

    # Submit the payloads through the real case creation endpoint.
    creation_response = client.post(
        "/cases/create",
        data={
            "title": title_payload,
            "description": description_payload,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert creation_response.status_code == 302

    # Verify that the original payloads were stored successfully.
    with app.app_context():
        assert SupportCase.query.count() == 1

        support_case = SupportCase.query.one()

        assert support_case.student_id == student_id
        assert support_case.title == title_payload
        assert support_case.description == description_payload
        assert support_case.status == "open"

        case_id = support_case.id

    # Act: retrieve the student case listing.
    listing_response = client.get("/cases/")

    assert listing_response.status_code == 200

    listing_html = listing_response.get_data(as_text=True)

    # Verify that the title is escaped rather than rendered as HTML.
    assert title_payload not in listing_html

    assert (
        "&lt;script&gt;alert(1)&lt;/script&gt;"
        in listing_html
    )

    # Verify that the description is excluded from the listing.
    assert description_payload not in listing_html
    assert "alert(2)" not in listing_html

    # Act: retrieve the individual support case.
    detail_response = client.get(f"/cases/{case_id}")

    assert detail_response.status_code == 200

    detail_html = detail_response.get_data(as_text=True)

    # Verify that neither payload is rendered as raw HTML.
    assert title_payload not in detail_html
    assert description_payload not in detail_html

    # Verify that both payloads are safely escaped.
    assert (
        "&lt;script&gt;alert(1)&lt;/script&gt;"
        in detail_html
    )

    assert (
        "&lt;img src=x onerror=&#34;alert(2)&#34;&gt;"
        in detail_html
    )

    # Verify that output escaping does not modify stored data.
    with app.app_context():
        assert SupportCase.query.count() == 1

        support_case = db.session.get(
            SupportCase,
            case_id
        )

        assert support_case is not None
        assert support_case.student_id == student_id
        assert support_case.title == title_payload
        assert support_case.description == description_payload
        assert support_case.status == "open"
        assert support_case.assigned_to is None


def test_case_viewing_preserves_database_integrity(app, client):
    """CASE-035: Verify read-only case viewing behaviour."""

    # Arrange: create independent student and staff accounts.
    student_id = create_test_user(
        app,
        email="integrity-student@example.com"
    )

    other_student_id = create_test_user(
        app,
        email="integrity-other@example.com"
    )

    staff_id = create_test_user(
        app,
        role="staff",
        email="integrity-staff@example.com"
    )

    own_case_id = create_test_case(
        app,
        student_id=student_id,
        title="Assigned Academic Support Case",
        description="Confidential academic support information.",
        status="in_progress",
        assigned_to=staff_id
    )

    other_case_id = create_test_case(
        app,
        student_id=other_student_id,
        title="Another Student Support Case",
        description="Confidential information belonging to another student."
    )

    def capture_database_snapshot():
        """Capture all persisted support case fields."""

        with app.app_context():
            support_cases = SupportCase.query.order_by(
                SupportCase.id
            ).all()

            return [
                {
                    "id": support_case.id,
                    "student_id": support_case.student_id,
                    "assigned_to": support_case.assigned_to,
                    "title": support_case.title,
                    "description": support_case.description,
                    "status": support_case.status,
                    "created_at": support_case.created_at,
                    "updated_at": support_case.updated_at
                }
                for support_case in support_cases
            ]

    login_test_user(client, "integrity-student@example.com")

    # Verify authenticated identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Capture the original database state.
    before_snapshot = capture_database_snapshot()

    assert len(before_snapshot) == 2

    # Act: perform authorised and unauthorised read requests.
    requests = (
        ("/cases/", 200),
        (f"/cases/{own_case_id}", 200),
        (f"/cases/{other_case_id}", 404),
        ("/cases/999999", 404),
        ("/cases/", 200),
        (f"/cases/{own_case_id}", 200)
    )

    for path, expected_status in requests:
        response = client.get(path)

        assert response.status_code == expected_status

        # Verify database integrity after every request.
        assert capture_database_snapshot() == before_snapshot

    # Capture the final database state.
    after_snapshot = capture_database_snapshot()

    # Assert: all persisted support case fields remain unchanged.
    assert after_snapshot == before_snapshot

    assert len(after_snapshot) == 2


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_case_viewing_rejects_unsupported_modification_methods(
    app,
    client,
    method
):
    """CASE-036: Reject unsupported case modification requests."""

    # Arrange: create two independent students.
    student_id = create_test_user(
        app,
        email="modification-student@example.com"
    )

    other_student_id = create_test_user(
        app,
        email="modification-other@example.com"
    )

    title = "Original Academic Support Case"

    description = "Original confidential support information."

    case_id = create_test_case(
        app,
        student_id=student_id,
        title=title,
        description=description
    )

    login_test_user(client, "modification-student@example.com")

    # Verify authenticated identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(client, "/cases/create")

    # Capture original timestamps.
    with app.app_context():
        support_case = db.session.get(SupportCase, case_id)

        original_created_at = support_case.created_at
        original_updated_at = support_case.updated_at

    # Prepare an attempted unauthorised modification.
    malicious_data = {
        "title": "Unauthorised Modified Title",
        "description": "Unauthorised Modified Description",
        "status": "resolved",
        "student_id": other_student_id,
        "assigned_to": other_student_id,
        "csrf_token": csrf_token
    }

    # Act: attempt modification through both read-only endpoints.
    for path in (
        "/cases/",
        f"/cases/{case_id}"
    ):
        response = client.open(
            path,
            method=method,
            data=malicious_data,
            headers={"X-CSRFToken": csrf_token},
            follow_redirects=False
        )

        # Assert: unsupported HTTP methods are rejected.
        assert response.status_code == 405

        html = response.get_data(as_text=True)

        assert title not in html
        assert description not in html

        # Verify that no persisted case fields were modified.
        with app.app_context():
            assert SupportCase.query.count() == 1

            support_case = db.session.get(
                SupportCase,
                case_id
            )

            assert support_case is not None
            assert support_case.student_id == student_id
            assert support_case.assigned_to is None
            assert support_case.title == title
            assert support_case.description == description
            assert support_case.status == "open"

            assert support_case.created_at == original_created_at
            assert support_case.updated_at == original_updated_at

    # Verify that legitimate read access remains available.
    assert client.get("/cases/").status_code == 200

    assert client.get(
        f"/cases/{case_id}"
    ).status_code == 200


@pytest.mark.parametrize(
    "role, expected_visible",
    [
        ("student", True),
        ("admin", False),
        ("staff", False),
        (None, False),
    ],
    ids=["student", "admin", "staff", "anonymous"]
)
def test_student_navigation_is_role_restricted(
    app, client, role, expected_visible
):
    """NAV-006: Verify role-based student navigation visibility."""

    if role is not None:
        email = f"navigation-{role}@example.com"

        user_id = create_test_user(
            app,
            role=role,
            email=email
        )

        login_test_user(client, email)

        with client.session_transaction() as session:
            assert session.get("_user_id") == str(user_id)

    else:
        with client.session_transaction() as session:
            assert session.get("_user_id") is None

    response = client.get("/")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    navigation_elements = [
        "Student Support Services",
        "Create Support Case",
        "My Support Cases",
        'href="/cases/create"',
        'href="/cases/"'
    ]

    for element in navigation_elements:
        if expected_visible:
            assert element in html
        else:
            assert element not in html
