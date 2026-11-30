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
            email=email or f"creation-{role}@example.com",
            role=role,
            status=status
        )

        user.set_password(TEST_PASSWORD)

        db.session.add(user)
        db.session.commit()

        return user.id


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


def test_authenticated_student_can_create_support_case(app, client):
    """CASE-013: Verify secure authenticated student case creation."""

    # Arrange: create and authenticate an active student.
    student_id = create_test_user(
        app,
        role="student",
        status="active"
    )

    login_test_user(client, "creation-student@example.com")

    csrf_token = get_csrf_token(client, "/cases/create")

    title = "Academic Support Request"

    description = (
        "I would like assistance with accessing "
        "academic support resources."
    )

    # Verify that no support cases exist before submission.
    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: submit a legitimate support case.
    response = client.post(
        "/cases/create",
        data={
            "title": title,
            "description": description,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: verify the successful redirect.
    assert response.status_code == 302
    assert response.headers["Location"] == "/cases/create"

    # Verify that the success notification is displayed.
    confirmation = client.get(response.headers["Location"])

    assert confirmation.status_code == 200

    assert (
        "Support case submitted successfully."
        in confirmation.get_data(as_text=True)
    )

    # Assert: independently verify database persistence.
    with app.app_context():

        assert SupportCase.query.count() == 1

        support_case = SupportCase.query.one()

        assert support_case.id is not None
        assert support_case.student_id == student_id
        assert support_case.title == title
        assert support_case.description == description
        assert support_case.status == "open"
        assert support_case.assigned_to is None
        assert support_case.created_at is not None
        assert support_case.updated_at is not None

        assert support_case.student.role == "student"
        assert support_case.student.status == "active"


def test_unauthenticated_user_cannot_create_support_case(app, client):
    """CASE-014: Reject unauthenticated case creation requests."""

    # Arrange: obtain a valid CSRF token without authenticating.
    csrf_token = get_csrf_token(client, "/login")

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: attempt to access the case creation page.
    get_response = client.get(
        "/cases/create",
        follow_redirects=False
    )

    # Assert: unauthenticated page access is rejected.
    assert get_response.status_code == 302

    assert get_response.headers["Location"].startswith(
        "/login?"
    )

    # Act: attempt direct case submission without authentication.
    post_response = client.post(
        "/cases/create",
        data={
            "title": "Unauthorised Support Request",
            "description": (
                "This synthetic request attempts to create "
                "a case without authentication."
            ),
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: unauthenticated submission is rejected.
    assert post_response.status_code == 302

    assert post_response.headers["Location"].startswith(
        "/login?"
    )

    # Verify that no unauthorised database changes occurred.
    with app.app_context():
        assert SupportCase.query.count() == 0


def test_administrator_cannot_create_support_case(app, client):
    """CASE-015: Enforce student-only case creation permissions."""

    # Arrange: create and authenticate an administrator.
    create_test_user(
        app,
        role="admin",
        status="active"
    )

    login_test_user(client, "creation-admin@example.com")

    # Confirm that the administrator is authenticated.
    admin_response = client.get("/admin")

    assert admin_response.status_code == 200

    # Obtain a valid CSRF token from the authenticated session.
    csrf_token = get_csrf_token(client, "/admin/users")

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: attempt to access the student case creation page.
    get_response = client.get(
        "/cases/create",
        follow_redirects=False
    )

    # Assert: administrator access is forbidden.
    assert get_response.status_code == 403

    # Act: attempt direct case creation.
    post_response = client.post(
        "/cases/create",
        data={
            "title": "Administrator Support Request",
            "description": (
                "This synthetic request attempts to create "
                "a support case using an administrator account."
            ),
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: unauthorised submission is forbidden.
    assert post_response.status_code == 403

    # Verify that no unauthorised case was created.
    with app.app_context():
        assert SupportCase.query.count() == 0


def test_staff_cannot_create_support_case(app, client):
    """CASE-016: Reject case creation by authenticated staff."""

    # Arrange: create and authenticate an active staff member.
    staff_id = create_test_user(
        app,
        role="staff",
        status="active"
    )

    login_test_user(client, "creation-staff@example.com")

    # Verify that the authenticated session belongs to staff.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(staff_id)

    # Obtain a valid CSRF token from the same session.
    csrf_token = get_csrf_token(client, "/login")

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: attempt to access the student case creation page.
    get_response = client.get(
        "/cases/create",
        follow_redirects=False
    )

    # Assert: staff access is forbidden.
    assert get_response.status_code == 403

    # Act: attempt direct case creation.
    post_response = client.post(
        "/cases/create",
        data={
            "title": "Staff Support Request",
            "description": (
                "This synthetic request attempts to create "
                "a support case using a staff account."
            ),
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: unauthorised submission is forbidden.
    assert post_response.status_code == 403

    # Verify that no unauthorised database changes occurred.
    with app.app_context():
        assert SupportCase.query.count() == 0


def test_case_creation_rejects_missing_csrf_token(app, client):
    """CASE-017: Reject case creation without a CSRF token."""

    # Arrange: create and authenticate an active student.
    student_id = create_test_user(
        app,
        role="student",
        status="active"
    )

    login_test_user(client, "creation-student@example.com")

    # Confirm that the student is authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Confirm that the student can access the legitimate form.
    form_response = client.get("/cases/create")

    assert form_response.status_code == 200

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: submit valid case data without a CSRF token.
    response = client.post(
        "/cases/create",
        data={
            "title": "CSRF Security Test",
            "description": (
                "This synthetic request deliberately omits "
                "the required CSRF token."
            )
        },
        follow_redirects=False
    )

    # Assert: the request is rejected by CSRF protection.
    assert response.status_code == 400

    assert (
        "The CSRF token is missing."
        in response.get_data(as_text=True)
    )

    # Verify that the rejected request created no case.
    with app.app_context():
        assert SupportCase.query.count() == 0


def test_case_creation_prevents_ownership_manipulation(app, client):
    """CASE-018: Prevent manipulation of support case ownership."""

    # Arrange: create two independent active student accounts.
    attacker_id = create_test_user(
        app,
        role="student",
        status="active",
        email="attacker@example.com"
    )

    target_id = create_test_user(
        app,
        role="student",
        status="active",
        email="target@example.com"
    )

    assert attacker_id != target_id

    # Authenticate only the attacking student.
    login_test_user(client, "attacker@example.com")

    csrf_token = get_csrf_token(client, "/cases/create")

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: attempt to assign ownership to another student.
    response = client.post(
        "/cases/create",
        data={
            "title": "Ownership Manipulation Test",
            "description": (
                "This synthetic request attempts to assign "
                "case ownership to another student."
            ),
            "student_id": str(target_id),
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: legitimate case submission remains successful.
    assert response.status_code == 302
    assert response.headers["Location"] == "/cases/create"

    # Verify that the malicious ownership parameter was ignored.
    with app.app_context():

        assert SupportCase.query.count() == 1

        support_case = SupportCase.query.one()

        assert support_case.student_id == attacker_id
        assert support_case.student_id != target_id

        assert support_case.status == "open"
        assert support_case.assigned_to is None

        # Verify that no case belongs to the targeted student.
        assert SupportCase.query.filter_by(
            student_id=target_id
        ).count() == 0


def test_case_creation_prevents_status_and_assignment_manipulation(
    app, client
):
    """CASE-019: Prevent unauthorised status and assignment changes."""

    # Arrange: create an active student and an active staff member.
    student_id = create_test_user(
        app,
        role="student",
        status="active"
    )

    staff_id = create_test_user(
        app,
        role="staff",
        status="active"
    )

    assert student_id != staff_id

    login_test_user(client, "creation-student@example.com")

    csrf_token = get_csrf_token(client, "/cases/create")

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: submit valid case content with unauthorised parameters.
    response = client.post(
        "/cases/create",
        data={
            "title": "Status and Assignment Manipulation Test",
            "description": (
                "This synthetic request attempts to bypass "
                "the authorised case lifecycle and staff "
                "assignment controls."
            ),
            "status": "resolved",
            "assigned_to": str(staff_id),
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: legitimate case content is accepted.
    assert response.status_code == 302
    assert response.headers["Location"] == "/cases/create"

    # Verify that unauthorised parameters were ignored.
    with app.app_context():

        assert SupportCase.query.count() == 1

        support_case = SupportCase.query.one()

        assert support_case.student_id == student_id

        assert support_case.status == "open"
        assert support_case.status != "resolved"

        assert support_case.assigned_to is None
        assert support_case.assignee is None

        # Verify that no case was assigned to the staff member.
        assert SupportCase.query.filter_by(
            assigned_to=staff_id
        ).count() == 0

        # Verify that no resolved case was created.
        assert SupportCase.query.filter_by(
            status="resolved"
        ).count() == 0


@pytest.mark.parametrize(
    "title, description",
    [
        ("", "A valid synthetic support case description."),
        ("Academic Support Request", ""),
        ("", ""),
        ("   ", "A valid synthetic support case description."),
        ("Academic Support Request", "   ")
    ],
    ids=[
        "empty-title",
        "empty-description",
        "both-fields-empty",
        "whitespace-only-title",
        "whitespace-only-description"
    ]
)
def test_case_creation_rejects_missing_required_fields(
    app, client, title, description
):
    """CASE-020: Enforce required case creation fields."""

    # Arrange: authenticate an active student.
    create_test_user(
        app,
        role="student",
        status="active"
    )

    login_test_user(client, "creation-student@example.com")

    csrf_token = get_csrf_token(client, "/cases/create")

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: submit incomplete or whitespace-only case data.
    response = client.post(
        "/cases/create",
        data={
            "title": title,
            "description": description,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: the form is redisplayed with validation errors.
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    expected_errors = (
        int(not title.strip())
        + int(not description.strip())
    )

    assert html.count("This field is required.") == expected_errors

    assert "Support case submitted successfully." not in html

    # Verify that invalid submissions created no database records.
    with app.app_context():
        assert SupportCase.query.count() == 0


@pytest.mark.parametrize(
    "title_length, description_length, expected_valid",
    [
        (4, 10, False),
        (5, 9, False),
        (4, 9, False),
        (5, 10, True)
    ],
    ids=[
        "title-below-minimum",
        "description-below-minimum",
        "both-below-minimum",
        "exact-minimum-boundaries"
    ]
)
def test_case_creation_enforces_minimum_input_lengths(
    app, client, title_length, description_length, expected_valid
):
    """CASE-021: Verify minimum input length boundaries."""

    # Arrange: create and authenticate an active student.
    student_id = create_test_user(
        app,
        role="student",
        status="active"
    )

    login_test_user(client, "creation-student@example.com")

    csrf_token = get_csrf_token(client, "/cases/create")

    title = "T" * title_length
    description = "D" * description_length

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: submit data at or below the permitted boundaries.
    response = client.post(
        "/cases/create",
        data={
            "title": title,
            "description": description,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: verify the expected validation outcome.
    if expected_valid:

        assert response.status_code == 302
        assert response.headers["Location"] == "/cases/create"

        with app.app_context():

            assert SupportCase.query.count() == 1

            support_case = SupportCase.query.one()

            assert support_case.student_id == student_id
            assert support_case.title == title
            assert support_case.description == description
            assert support_case.status == "open"
            assert support_case.assigned_to is None

    else:

        assert response.status_code == 200

        html = response.get_data(as_text=True)

        title_error = (
            "Title must contain between 5 and 150 characters."
        )

        description_error = (
            "Description must contain between 10 and 5000 characters."
        )

        assert (title_error in html) == (title_length < 5)

        assert (description_error in html) == (
            description_length < 10
        )

        assert "Support case submitted successfully." not in html

        with app.app_context():
            assert SupportCase.query.count() == 0


@pytest.mark.parametrize(
    "title_length, description_length, expected_valid",
    [
        (151, 5000, False),
        (150, 5001, False),
        (151, 5001, False),
        (150, 5000, True)
    ],
    ids=[
        "title-exceeds-maximum",
        "description-exceeds-maximum",
        "both-exceed-maximum",
        "exact-maximum-boundaries"
    ]
)
def test_case_creation_enforces_maximum_input_lengths(
    app, client, title_length, description_length, expected_valid
):
    """CASE-022: Verify maximum input length boundaries."""

    # Arrange: create and authenticate an active student.
    student_id = create_test_user(
        app,
        role="student",
        status="active"
    )

    login_test_user(client, "creation-student@example.com")

    csrf_token = get_csrf_token(client, "/cases/create")

    title = "T" * title_length
    description = "D" * description_length

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: submit data at or above the permitted boundaries.
    response = client.post(
        "/cases/create",
        data={
            "title": title,
            "description": description,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: verify the expected validation outcome.
    if expected_valid:

        assert response.status_code == 302
        assert response.headers["Location"] == "/cases/create"

        with app.app_context():

            assert SupportCase.query.count() == 1

            support_case = SupportCase.query.one()

            assert support_case.student_id == student_id
            assert support_case.title == title
            assert support_case.description == description

            assert len(support_case.title) == 150
            assert len(support_case.description) == 5000

            assert support_case.status == "open"
            assert support_case.assigned_to is None

    else:

        assert response.status_code == 200

        html = response.get_data(as_text=True)

        title_error = (
            "Title must contain between 5 and 150 characters."
        )

        description_error = (
            "Description must contain between 10 and 5000 characters."
        )

        assert (title_error in html) == (title_length > 150)

        assert (description_error in html) == (
            description_length > 5000
        )

        assert "Support case submitted successfully." not in html

        with app.app_context():
            assert SupportCase.query.count() == 0


def test_case_creation_normalises_whitespace(app, client):
    """CASE-023: Verify secure input whitespace normalisation."""

    # Arrange: create and authenticate an active student.
    student_id = create_test_user(
        app,
        role="student",
        status="active"
    )

    login_test_user(client, "creation-student@example.com")

    csrf_token = get_csrf_token(client, "/cases/create")

    expected_title = "Academic Support Request"

    expected_description = (
        "I require assistance with academic support.\n"
        "Please provide further guidance."
    )

    submitted_title = f"   {expected_title}   "

    submitted_description = (
        f"\n\t  {expected_description}  \t\n"
    )

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: submit case content with surrounding whitespace.
    response = client.post(
        "/cases/create",
        data={
            "title": submitted_title,
            "description": submitted_description,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Assert: the normalised submission is accepted.
    assert response.status_code == 302
    assert response.headers["Location"] == "/cases/create"

    # Verify that normalised content was stored correctly.
    with app.app_context():

        assert SupportCase.query.count() == 1

        support_case = SupportCase.query.one()

        assert support_case.student_id == student_id

        assert support_case.title == expected_title
        assert support_case.description == expected_description

        assert support_case.title != submitted_title
        assert support_case.description != submitted_description

        # Verify preservation of meaningful internal formatting.
        assert "\n" in support_case.description

        # Verify that security attributes remain unchanged.
        assert support_case.status == "open"
        assert support_case.assigned_to is None


@pytest.mark.parametrize(
    "target_field",
    ["title", "description"],
    ids=["title-xss-payload", "description-xss-payload"]
)
def test_case_creation_safely_escapes_html_input(
    app, client, target_field
):
    """CASE-024: Verify safe rendering of potentially malicious HTML."""

    # Arrange: create and authenticate an active student.
    create_test_user(
        app,
        role="student",
        status="active"
    )

    login_test_user(client, "creation-student@example.com")

    csrf_token = get_csrf_token(client, "/cases/create")

    # Use a harmless synthetic XSS test payload.
    payload = "<script>alert(1)</script>"

    escaped_payload = (
        "&lt;script&gt;alert(1)&lt;/script&gt;"
    )

    # Leave the other required field empty to force form redisplay.
    data = {
        "title": "",
        "description": "",
        "csrf_token": csrf_token
    }

    data[target_field] = payload

    with app.app_context():
        assert SupportCase.query.count() == 0

    # Act: submit potentially malicious HTML.
    response = client.post(
        "/cases/create",
        data=data,
        follow_redirects=False
    )

    # Assert: the invalid form is redisplayed.
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "This field is required." in html

    # Verify that the raw executable markup is not rendered.
    assert payload not in html

    # Verify that the submitted content is safely escaped.
    assert escaped_payload in html

    assert "Support case submitted successfully." not in html

    # Verify that the invalid submission created no case.
    with app.app_context():
        assert SupportCase.query.count() == 0
