import re
from datetime import datetime, timezone

from app import db
from app.models import User


def get_csrf_token(client, path="/login"):
    """Extract a genuine CSRF token from a rendered form."""

    response = client.get(path)

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"',
        html
    )

    assert match is not None, "CSRF token not found in form."

    return match.group(1)


def create_test_user(
    app,
    full_name,
    email,
    password,
    role,
    status
):
    """Create a synthetic user in the isolated test database."""

    with app.app_context():

        user = User(
            full_name=full_name,
            email=email,
            role=role,
            status=status
        )

        # Use the application's password hashing mechanism.
        user.set_password(password)

        # Persist the test account.
        db.session.add(user)
        db.session.commit()

        # Capture the identifier before leaving the context.
        user_id = user.id

    return user_id


def login_test_user(client, email, password, expected_user_id):
    """Authenticate a test user through the actual login endpoint."""

    # Obtain a genuine login CSRF token.
    csrf_token = get_csrf_token(client)

    # Submit valid login credentials.
    response = client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify successful authentication.
    assert response.status_code == 302
    assert response.headers["Location"] == "/"

    # Verify the authenticated user's session identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(expected_user_id)

    return response


def test_admin_can_view_pending_students(app, client):
    """ADM-001: Verify administrator access to pending student accounts."""

    admin_email = "admin@example.com"
    admin_password = "TestAdminPassword123!"

    # Create an active administrator account.
    admin_id = create_test_user(
        app,
        full_name="Test Administrator",
        email=admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create a pending student account.
    student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestStudentPassword123!",
        role="student",
        status="pending"
    )

    # Authenticate through the actual login endpoint.
    login_test_user(
        client,
        admin_email,
        admin_password,
        admin_id
    )

    # Access the protected administrator page.
    response = client.get("/admin/users")

    # Verify successful authorised access.
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    # Verify that the expected page is displayed.
    assert "Administrator - Pending Student Accounts" in html

    # Verify that the pending student is displayed.
    assert "Pending Test Student" in html
    assert "pending@example.com" in html

    # Verify that the correct approval endpoint is rendered.
    assert f'action="/admin/users/{student_id}/approve"' in html

    # Verify that the approval form uses POST.
    assert (
        f'<form method="POST" '
        f'action="/admin/users/{student_id}/approve"'
    ) in html

    # Verify that viewing the account does not approve it.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "pending"
        assert student.is_active is False
        assert student.approved_by is None
        assert student.approved_at is None

    # Verify that the administrator remains authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)


def test_pending_student_list_excludes_ineligible_accounts(app, client):
    """ADM-002: Verify that only pending student accounts are displayed."""

    admin_email = "admin@example.com"
    admin_password = "TestAdminPassword123!"

    # Create an active administrator.
    admin_id = create_test_user(
        app,
        full_name="Test Administrator",
        email=admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create an eligible pending student.
    pending_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestStudentPassword123!",
        role="student",
        status="pending"
    )

    # Create accounts that must not appear in the pending list.
    ineligible_accounts = [
        ("Active Student", "active@example.com", "student", "active"),
        ("Approved Student", "approved@example.com", "student", "approved"),
        ("Rejected Student", "rejected@example.com", "student", "rejected"),
        ("Inactive Student", "inactive@example.com", "student", "inactive"),
        ("Pending Administrator", "pendingadmin@example.com", "admin", "pending")
    ]

    ineligible_ids = []

    for full_name, email, role, status in ineligible_accounts:
        user_id = create_test_user(
            app,
            full_name=full_name,
            email=email,
            password="TestAccountPassword123!",
            role=role,
            status=status
        )

        ineligible_ids.append(user_id)

    # Authenticate the administrator.
    login_test_user(
        client,
        admin_email,
        admin_password,
        admin_id
    )

    # Request the pending student accounts page.
    response = client.get("/admin/users")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    # Verify that the eligible pending student is displayed.
    assert "Pending Test Student" in html
    assert "pending@example.com" in html
    assert f'action="/admin/users/{pending_id}/approve"' in html

    # Verify that ineligible account details are not displayed.
    for full_name, email, role, status in ineligible_accounts:
        assert full_name not in html
        assert email not in html

    # Verify that ineligible accounts have no approval forms.
    for user_id in ineligible_ids:
        assert f'action="/admin/users/{user_id}/approve"' not in html

    # Verify that the authenticated administrator is also excluded.
    assert admin_email not in html
    assert f'action="/admin/users/{admin_id}/approve"' not in html

    # Verify that viewing the page did not modify account states.
    with app.app_context():
        assert User.query.count() == 7

        pending_student = db.session.get(User, pending_id)

        assert pending_student.status == "pending"
        assert pending_student.approved_by is None
        assert pending_student.approved_at is None

        for user_id, account in zip(
            ineligible_ids,
            ineligible_accounts
        ):
            user = db.session.get(User, user_id)

            assert user is not None
            assert user.role == account[2]
            assert user.status == account[3]
            assert user.approved_by is None
            assert user.approved_at is None

    # Verify that the administrator remains authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)


def test_admin_can_approve_pending_student(app, client):
    """ADM-003: Verify successful administrator approval of a student."""

    admin_email = "admin@example.com"
    admin_password = "TestAdminPassword123!"

    # Create an active administrator.
    admin_id = create_test_user(
        app,
        full_name="Test Administrator",
        email=admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create a pending student.
    student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestStudentPassword123!",
        role="student",
        status="pending"
    )

    # Verify the student's initial account state.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "pending"
        assert student.is_active is False
        assert student.approved_by is None
        assert student.approved_at is None

    # Authenticate the administrator.
    login_test_user(
        client,
        admin_email,
        admin_password,
        admin_id
    )

    # Obtain a genuine CSRF token from the administrator page.
    csrf_token = get_csrf_token(
        client,
        "/admin/users"
    )

    # Submit the protected approval request.
    response = client.post(
        f"/admin/users/{student_id}/approve",
        data={
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify successful approval and redirection.
    assert response.status_code == 302
    assert response.headers["Location"] == "/admin/users"

    # Verify that the account activation was persisted.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "active"
        assert student.is_active is True
        assert student.role == "student"
        assert student.approved_by == admin_id
        assert student.approved_at is not None

        # Verify that no additional accounts were created.
        assert User.query.count() == 2

    # Verify that the approved student is removed from the pending list.
    response = client.get("/admin/users")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "Student account approved successfully." in html
    assert "No pending student accounts found." in html
    assert "pending@example.com" not in html
    assert f'action="/admin/users/{student_id}/approve"' not in html

    # Verify that the administrator remains authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)


def test_approval_metadata_integrity(app, client):
    """ADM-004: Verify server-controlled approval metadata."""

    admin_email = "admin@example.com"
    admin_password = "TestAdminPassword123!"

    # Create the administrator performing the approval.
    admin_id = create_test_user(
        app,
        full_name="Test Administrator",
        email=admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create another administrator for the manipulation attempt.
    other_admin_id = create_test_user(
        app,
        full_name="Other Administrator",
        email="otheradmin@example.com",
        password="TestOtherAdminPassword123!",
        role="admin",
        status="active"
    )

    # Create a pending student.
    student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestStudentPassword123!",
        role="student",
        status="pending"
    )

    # Authenticate the actual administrator.
    login_test_user(
        client,
        admin_email,
        admin_password,
        admin_id
    )

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(
        client,
        "/admin/users"
    )

    # Record the time immediately before approval.
    before_approval = datetime.now(timezone.utc)

    # Attempt to manipulate approval metadata.
    response = client.post(
        f"/admin/users/{student_id}/approve",
        data={
            "csrf_token": csrf_token,
            "approved_by": str(other_admin_id),
            "approved_at": "2000-01-01T00:00:00"
        },
        follow_redirects=False
    )

    # Record the time immediately after approval.
    after_approval = datetime.now(timezone.utc)

    # Verify successful approval.
    assert response.status_code == 302
    assert response.headers["Location"] == "/admin/users"

    # Verify the integrity of the persisted approval metadata.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "active"
        assert student.role == "student"

        # Verify the actual administrator's identity.
        assert student.approved_by == admin_id
        assert student.approved_by != other_admin_id

        # Verify the approver relationship.
        assert student.approver is not None
        assert student.approver.id == admin_id
        assert student.approver.role == "admin"

        # Verify that the approval timestamp exists.
        assert student.approved_at is not None

        approval_time = student.approved_at

        # SQLite may return timestamps without timezone information.
        if approval_time.tzinfo is None:
            approval_time = approval_time.replace(
                tzinfo=timezone.utc
            )

        # Verify that the timestamp was generated during approval.
        assert before_approval <= approval_time <= after_approval

        # Verify that the manipulated timestamp was ignored.
        assert approval_time.year != 2000

        # Verify that no additional accounts were created.
        assert User.query.count() == 3

    # Verify that the actual administrator remains authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)


def test_unauthenticated_approval_attempt_denied(app, client):
    """ADM-005: Prevent unauthenticated student account approval."""

    # Create a pending student account.
    student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestStudentPassword123!",
        role="student",
        status="pending"
    )

    # Verify that the client is not authenticated.
    with client.session_transaction() as session:
        assert "_user_id" not in session

    # Obtain a genuine CSRF token without authenticating.
    csrf_token = get_csrf_token(
        client,
        "/login"
    )

    # Attempt to approve the student without authentication.
    response = client.post(
        f"/admin/users/{student_id}/approve",
        data={
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that authentication is required.
    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login?")

    # Verify that the unauthorised request did not change the account.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "pending"
        assert student.role == "student"
        assert student.is_active is False
        assert student.approved_by is None
        assert student.approved_at is None

        # Verify that no additional accounts were created.
        assert User.query.count() == 1

    # Verify that the client remains unauthenticated.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_student_approval_attempt_denied(app, client):
    """ADM-006: Prevent student privilege escalation through approval."""

    student_email = "active@example.com"
    student_password = "TestStudentPassword123!"

    # Create an active student attempting privilege escalation.
    active_student_id = create_test_user(
        app,
        full_name="Active Test Student",
        email=student_email,
        password=student_password,
        role="student",
        status="active"
    )

    # Create a pending student targeted by the approval attempt.
    pending_student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestPendingPassword123!",
        role="student",
        status="pending"
    )

    # Authenticate as a legitimate student.
    login_test_user(
        client,
        student_email,
        student_password,
        active_student_id
    )

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(
        client,
        "/login"
    )

    # Attempt to perform an administrator-only operation.
    response = client.post(
        f"/admin/users/{pending_student_id}/approve",
        data={
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that role-based access control denies the request.
    assert response.status_code == 403

    # Verify that the unauthorised request changed no account states.
    with app.app_context():
        pending_student = db.session.get(
            User,
            pending_student_id
        )

        assert pending_student is not None
        assert pending_student.status == "pending"
        assert pending_student.role == "student"
        assert pending_student.is_active is False
        assert pending_student.approved_by is None
        assert pending_student.approved_at is None

        # Verify that the requesting student gained no privileges.
        active_student = db.session.get(
            User,
            active_student_id
        )

        assert active_student is not None
        assert active_student.role == "student"
        assert active_student.status == "active"
        assert active_student.approved_by is None
        assert active_student.approved_at is None

        # Verify that no administrator accounts were created.
        assert User.query.filter_by(role="admin").count() == 0
        assert User.query.count() == 2

    # Verify that the original student session is preserved.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(active_student_id)


def test_approval_without_csrf_token_rejected(app, client):
    """ADM-007: Reject student approval without a CSRF token."""

    admin_email = "admin@example.com"
    admin_password = "TestAdminPassword123!"

    # Create an active administrator.
    admin_id = create_test_user(
        app,
        full_name="Test Administrator",
        email=admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create a pending student.
    student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestStudentPassword123!",
        role="student",
        status="pending"
    )

    # Authenticate the administrator.
    login_test_user(
        client,
        admin_email,
        admin_password,
        admin_id
    )

    # Verify that a genuine CSRF token is available.
    csrf_token = get_csrf_token(
        client,
        "/admin/users"
    )

    assert csrf_token

    # Deliberately omit the CSRF token from the approval request.
    response = client.post(
        f"/admin/users/{student_id}/approve",
        data={},
        follow_redirects=False
    )

    # Verify that CSRF protection rejects the request.
    assert response.status_code == 400
    assert b"The CSRF token is missing." in response.data

    # Verify that the rejected request did not activate the student.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "pending"
        assert student.role == "student"
        assert student.is_active is False
        assert student.approved_by is None
        assert student.approved_at is None

        # Verify that the administrator account remains unchanged.
        admin = db.session.get(User, admin_id)

        assert admin is not None
        assert admin.role == "admin"
        assert admin.status == "active"

        # Verify that no additional accounts were created.
        assert User.query.count() == 2

    # Verify that the administrator remains authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)


def test_approval_get_method_rejected(app, client):
    """ADM-008: Prevent student account approval through GET requests."""

    admin_email = "admin@example.com"
    admin_password = "TestAdminPassword123!"

    # Create an active administrator.
    admin_id = create_test_user(
        app,
        full_name="Test Administrator",
        email=admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create a pending student.
    student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestStudentPassword123!",
        role="student",
        status="pending"
    )

    # Authenticate the administrator.
    login_test_user(
        client,
        admin_email,
        admin_password,
        admin_id
    )

    # Attempt approval using an unsupported HTTP method.
    response = client.get(
        f"/admin/users/{student_id}/approve",
        follow_redirects=False
    )

    # Verify that the GET request is rejected.
    assert response.status_code == 405

    # Verify that POST is permitted but GET is not.
    allowed_methods = {
        method.strip()
        for method in response.headers["Allow"].split(",")
    }

    assert "POST" in allowed_methods
    assert "GET" not in allowed_methods

    # Verify that the rejected request did not modify the account.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "pending"
        assert student.role == "student"
        assert student.is_active is False
        assert student.approved_by is None
        assert student.approved_at is None

        # Verify that no additional accounts were created.
        assert User.query.count() == 2

    # Verify that the administrator remains authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)


def test_approval_of_nonexistent_account_rejected(app, client):
    """ADM-009: Reject approval of a nonexistent user account."""

    admin_email = "admin@example.com"
    admin_password = "TestAdminPassword123!"

    # Create an active administrator.
    admin_id = create_test_user(
        app,
        full_name="Test Administrator",
        email=admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create an existing pending student.
    student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestStudentPassword123!",
        role="student",
        status="pending"
    )

    # Define a nonexistent account identifier.
    nonexistent_user_id = 999999

    # Verify that the targeted account does not exist.
    with app.app_context():
        assert db.session.get(
            User,
            nonexistent_user_id
        ) is None

        assert User.query.count() == 2

    # Authenticate the administrator.
    login_test_user(
        client,
        admin_email,
        admin_password,
        admin_id
    )

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(
        client,
        "/admin/users"
    )

    # Attempt to approve a nonexistent account.
    response = client.post(
        f"/admin/users/{nonexistent_user_id}/approve",
        data={
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that the application handles the invalid identifier.
    assert response.status_code == 404

    # Verify that database integrity is preserved.
    with app.app_context():
        assert db.session.get(
            User,
            nonexistent_user_id
        ) is None

        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "pending"
        assert student.role == "student"
        assert student.is_active is False
        assert student.approved_by is None
        assert student.approved_at is None

        # Verify that the administrator account remains unchanged.
        admin = db.session.get(User, admin_id)

        assert admin is not None
        assert admin.role == "admin"
        assert admin.status == "active"

        # Verify that no unintended accounts were created.
        assert User.query.count() == 2

    # Verify that the administrator remains authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)


def test_repeated_student_approval_rejected(app, client):
    """ADM-010: Prevent repeated approval and metadata overwriting."""

    first_admin_email = "admin1@example.com"
    second_admin_email = "admin2@example.com"
    admin_password = "TestAdminPassword123!"

    # Create the original approving administrator.
    first_admin_id = create_test_user(
        app,
        full_name="First Test Administrator",
        email=first_admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create a second administrator.
    second_admin_id = create_test_user(
        app,
        full_name="Second Test Administrator",
        email=second_admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create a pending student.
    student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email="pending@example.com",
        password="TestStudentPassword123!",
        role="student",
        status="pending"
    )

    # Authenticate the first administrator.
    login_test_user(
        client,
        first_admin_email,
        admin_password,
        first_admin_id
    )

    csrf_token = get_csrf_token(
        client,
        "/admin/users"
    )

    # Perform the original legitimate approval.
    first_response = client.post(
        f"/admin/users/{student_id}/approve",
        data={
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert first_response.status_code == 302
    assert first_response.headers["Location"] == "/admin/users"

    # Record the original approval metadata.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "active"
        assert student.is_active is True
        assert student.approved_by == first_admin_id
        assert student.approved_at is not None

        original_approved_by = student.approved_by
        original_approved_at = student.approved_at

    # Create an independent session for the second administrator.
    second_client = app.test_client()

    login_test_user(
        second_client,
        second_admin_email,
        admin_password,
        second_admin_id
    )

    second_csrf_token = get_csrf_token(
        second_client,
        "/admin/users"
    )

    # Attempt to approve the already active student.
    second_response = second_client.post(
        f"/admin/users/{student_id}/approve",
        data={
            "csrf_token": second_csrf_token
        },
        follow_redirects=False
    )

    # Verify that repeated approval is rejected.
    assert second_response.status_code == 409

    # Verify that the original approval metadata is preserved.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "active"
        assert student.role == "student"
        assert student.is_active is True

        assert student.approved_by == original_approved_by
        assert student.approved_at == original_approved_at

        assert student.approved_by == first_admin_id
        assert student.approved_by != second_admin_id

        # Verify that no unintended accounts were created.
        assert User.query.count() == 3

    # Verify that both administrator sessions remain independent.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(first_admin_id)

    with second_client.session_transaction() as session:
        assert session.get("_user_id") == str(second_admin_id)


def test_approval_of_administrator_account_rejected(app, client):
    """ADM-011: Prevent administrator approval through the student endpoint."""

    admin_email = "admin@example.com"
    admin_password = "TestAdminPassword123!"

    # Create an active administrator.
    admin_id = create_test_user(
        app,
        full_name="Active Test Administrator",
        email=admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create a synthetic pending administrator account.
    target_admin_id = create_test_user(
        app,
        full_name="Pending Test Administrator",
        email="pendingadmin@example.com",
        password="TestPendingAdmin123!",
        role="admin",
        status="pending"
    )

    # Verify the target account's initial state.
    with app.app_context():
        target_admin = db.session.get(User, target_admin_id)

        assert target_admin is not None
        assert target_admin.role == "admin"
        assert target_admin.status == "pending"
        assert target_admin.is_active is False
        assert target_admin.approved_by is None
        assert target_admin.approved_at is None

    # Authenticate the active administrator.
    login_test_user(
        client,
        admin_email,
        admin_password,
        admin_id
    )

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(
        client,
        "/admin/users"
    )

    # Attempt to approve an administrator through the student endpoint.
    response = client.post(
        f"/admin/users/{target_admin_id}/approve",
        data={
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that the invalid approval operation is rejected.
    assert response.status_code == 409

    # Verify that the target administrator remains unchanged.
    with app.app_context():
        target_admin = db.session.get(User, target_admin_id)

        assert target_admin is not None
        assert target_admin.role == "admin"
        assert target_admin.status == "pending"
        assert target_admin.is_active is False
        assert target_admin.approved_by is None
        assert target_admin.approved_at is None

        # Verify that the requesting administrator remains unchanged.
        admin = db.session.get(User, admin_id)

        assert admin is not None
        assert admin.role == "admin"
        assert admin.status == "active"

        # Verify that no unintended accounts were created.
        assert User.query.count() == 2

        # Verify that only the original administrator is active.
        assert User.query.filter_by(
            role="admin",
            status="active"
        ).count() == 1

    # Verify that the requesting administrator remains authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)


def test_approved_student_can_authenticate(app, client):
    """ADM-012: Verify the complete student approval lifecycle."""

    admin_email = "admin@example.com"
    admin_password = "TestAdminPassword123!"

    student_email = "pending@example.com"
    student_password = "TestStudentPassword123!"

    # Create an active administrator.
    admin_id = create_test_user(
        app,
        full_name="Test Administrator",
        email=admin_email,
        password=admin_password,
        role="admin",
        status="active"
    )

    # Create a pending student.
    student_id = create_test_user(
        app,
        full_name="Pending Test Student",
        email=student_email,
        password=student_password,
        role="student",
        status="pending"
    )

    # Create an independent student client.
    student_client = app.test_client()

    # Obtain a genuine CSRF token for the student login attempt.
    student_csrf_token = get_csrf_token(
        student_client,
        "/login"
    )

    # Attempt authentication before administrator approval.
    pending_response = student_client.post(
        "/login",
        data={
            "email": student_email,
            "password": student_password,
            "csrf_token": student_csrf_token
        },
        follow_redirects=False
    )

    # Verify that pending student authentication is denied.
    assert pending_response.status_code == 200

    assert (
        b"Your account is awaiting staff approval."
        in pending_response.data
    )

    with student_client.session_transaction() as session:
        assert "_user_id" not in session

    # Verify the student's initial database state.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "pending"
        assert student.is_active is False
        assert student.approved_by is None
        assert student.approved_at is None

    # Authenticate the administrator.
    login_test_user(
        client,
        admin_email,
        admin_password,
        admin_id
    )

    # Obtain a genuine administrator CSRF token.
    admin_csrf_token = get_csrf_token(
        client,
        "/admin/users"
    )

    # Approve the pending student.
    approval_response = client.post(
        f"/admin/users/{student_id}/approve",
        data={
            "csrf_token": admin_csrf_token
        },
        follow_redirects=False
    )

    # Verify successful approval.
    assert approval_response.status_code == 302

    assert (
        approval_response.headers["Location"]
        == "/admin/users"
    )

    # Verify the approved student's database state.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student is not None
        assert student.status == "active"
        assert student.role == "student"
        assert student.is_active is True
        assert student.approved_by == admin_id
        assert student.approved_at is not None

    # Authenticate the student after administrator approval.
    login_test_user(
        student_client,
        student_email,
        student_password,
        student_id
    )

    # Verify that approval did not grant administrator privileges.
    assert student_client.get("/admin").status_code == 403

    assert (
        student_client.get("/admin/users").status_code
        == 403
    )

    # Verify that both authenticated sessions remain independent.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)

    with student_client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Verify final account integrity.
    with app.app_context():
        student = db.session.get(User, student_id)

        assert student.status == "active"
        assert student.role == "student"
        assert student.approved_by == admin_id
        assert student.approved_at is not None

        assert User.query.count() == 2
        assert User.query.filter_by(role="admin").count() == 1
