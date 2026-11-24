import re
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


def test_valid_admin_login(app, client):
    """AUTH-001: Verify successful administrator authentication."""

    email = "admin@example.com"
    password = "TestAdminPassword123!"

    # Create an administrator in the isolated test database.
    with app.app_context():
        admin = User(
            full_name="Test Administrator",
            email=email,
            role="admin",
            status="active"
        )

        admin.set_password(password)

        db.session.add(admin)
        db.session.commit()

        admin_id = admin.id

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(client)

    # Submit valid administrator credentials.
    response = client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify successful login and redirection.
    assert response.status_code == 302
    assert response.headers["Location"] == "/"

    # Verify that the correct user is authenticated.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(admin_id)

    # Verify access to the protected administrator dashboard.
    response = client.get("/admin")

    assert response.status_code == 200


def test_valid_student_login(app, client):
    """AUTH-002: Verify successful active student authentication."""

    email = "student@example.com"
    password = "TestStudentPassword123!"

    # Create an active student in the isolated database.
    with app.app_context():
        student = User(
            full_name="Test Student",
            email=email,
            role="student",
            status="active"
        )

        student.set_password(password)

        db.session.add(student)
        db.session.commit()

        student_id = student.id

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(client)

    # Submit valid student credentials.
    response = client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify successful login and redirection.
    assert response.status_code == 302
    assert response.headers["Location"] == "/"

    # Verify the authenticated student identity.
    with client.session_transaction() as session:
        assert session.get("_user_id") == str(student_id)

    # Verify successful access to the home page.
    response = client.get("/")

    assert response.status_code == 200


def test_incorrect_password_rejected(app, client):
    """AUTH-003: Verify that incorrect credentials are rejected."""

    email = "student@example.com"
    correct_password = "TestStudentPassword123!"
    incorrect_password = "WrongPassword456!"

    # Create an active student in the isolated database.
    with app.app_context():
        student = User(
            full_name="Test Student",
            email=email,
            role="student",
            status="active"
        )

        student.set_password(correct_password)

        db.session.add(student)
        db.session.commit()

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(client)

    # Attempt authentication using an incorrect password.
    response = client.post(
        "/login",
        data={
            "email": email,
            "password": incorrect_password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that the login page is returned.
    assert response.status_code == 200

    # Verify that a generic authentication error is displayed.
    assert b"Invalid email address or password." in response.data

    # Verify that no authenticated session is established.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_unknown_email_rejected(app, client):
    """AUTH-004: Verify that unknown email addresses are rejected."""

    email = "unknown@example.com"
    password = "TestPassword123!"

    # Confirm that the account does not exist.
    with app.app_context():
        assert User.query.filter_by(email=email).first() is None

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(client)

    # Attempt login using an unregistered email address.
    response = client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that the login page is returned.
    assert response.status_code == 200

    # Verify that the generic authentication error is displayed.
    assert b"Invalid email address or password." in response.data

    # Verify that no authenticated session is established.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_pending_student_login_rejected(app, client):
    """AUTH-005: Verify that pending students cannot authenticate."""

    email = "pending@example.com"
    password = "TestPendingPassword123!"

    # Create a pending student in the isolated database.
    with app.app_context():
        student = User(
            full_name="Pending Student",
            email=email,
            role="student",
            status="pending"
        )

        student.set_password(password)

        db.session.add(student)
        db.session.commit()

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(client)

    # Attempt login using valid credentials.
    response = client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that the login page is returned.
    assert response.status_code == 200

    # Verify that the account approval message is displayed.
    assert b"Your account is awaiting staff approval." in response.data

    # Verify that no authenticated session is established.
    with client.session_transaction() as session:
        assert "_user_id" not in session

    # Verify that the account remains pending.
    with app.app_context():
        student = User.query.filter_by(email=email).one()

        assert student.status == "pending"
        assert student.approved_by is None
        assert student.approved_at is None


def test_rejected_student_login_denied(app, client):
    """AUTH-006: Verify that rejected students cannot authenticate."""

    email = "rejected@example.com"
    password = "TestRejectedPassword123!"

    # Create a rejected student in the isolated database.
    with app.app_context():
        student = User(
            full_name="Rejected Student",
            email=email,
            role="student",
            status="rejected"
        )

        student.set_password(password)

        db.session.add(student)
        db.session.commit()

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(client)

    # Attempt login using valid credentials.
    response = client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that the login page is returned.
    assert response.status_code == 200

    # Verify that the rejection message is displayed.
    assert (
        b"Your account has not been approved. Please contact support."
        in response.data
    )

    # Verify that no authenticated session is established.
    with client.session_transaction() as session:
        assert "_user_id" not in session

    # Verify that the account remains rejected.
    with app.app_context():
        student = User.query.filter_by(email=email).one()

        assert student.status == "rejected"
        assert student.approved_by is None
        assert student.approved_at is None


def test_inactive_student_login_denied(app, client):
    """AUTH-007: Verify that inactive students cannot authenticate."""

    email = "inactive@example.com"
    password = "TestInactivePassword123!"

    # Create an inactive student in the isolated database.
    with app.app_context():
        student = User(
            full_name="Inactive Student",
            email=email,
            role="student",
            status="inactive"
        )

        student.set_password(password)

        db.session.add(student)
        db.session.commit()

    # Obtain a genuine CSRF token.
    csrf_token = get_csrf_token(client)

    # Attempt login using valid credentials.
    response = client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that the login page is returned.
    assert response.status_code == 200

    # Verify that the inactive account message is displayed.
    assert b"Your account is not active." in response.data

    # Verify that no authenticated session is established.
    with client.session_transaction() as session:
        assert "_user_id" not in session

    # Verify that the account remains inactive.
    with app.app_context():
        student = User.query.filter_by(email=email).one()

        assert student.status == "inactive"
