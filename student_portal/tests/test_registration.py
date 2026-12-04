import re

from app import db
from app.models import User


def get_registration_csrf_token(client):
    """Extract a genuine CSRF token from the registration form."""

    response = client.get("/register")

    # Verify that the registration page is accessible.
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    # Extract the CSRF token from the hidden form field.
    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"',
        html
    )

    assert match is not None, "Registration CSRF token not found."

    return match.group(1)


def test_valid_student_registration(app, client):
    """REG-001: Verify successful registration using valid student details."""

    full_name = "Test Student"
    email = "student@example.com"
    password = "TestStudentPassword123!"

    # Verify that the account does not already exist.
    with app.app_context():
        assert User.query.filter_by(email=email).first() is None

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Submit valid registration details.
    response = client.post(
        "/register",
        data={
            "full_name": full_name,
            "email": email,
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify successful registration and redirection.
    assert response.status_code == 302
    assert response.headers["Location"] == "/register"

    # Verify that the account exists in the database.
    with app.app_context():
        student = User.query.filter_by(email=email).first()

        assert student is not None
        assert student.full_name == full_name
        assert student.email == email

        # Verify that exactly one account has been created.
        assert User.query.count() == 1

    # Verify that registration does not automatically log in the student.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_registration_defaults_to_pending_status(app, client):
    """REG-002: Verify that newly registered students require approval."""

    email = "student@example.com"
    password = "TestStudentPassword123!"

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Register a new student.
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify successful registration.
    assert response.status_code == 302

    # Verify the default account security properties.
    with app.app_context():
        student = User.query.filter_by(email=email).first()

        assert student is not None
        assert student.role == "student"
        assert student.status == "pending"
        assert student.is_active is False

        # Verify that no approval has been recorded.
        assert student.approved_by is None
        assert student.approved_at is None

    # Verify that no authenticated session exists.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_registration_password_is_securely_hashed(app, client):
    """REG-003: Verify secure password storage during registration."""

    email = "student@example.com"
    password = "TestStudentPassword123!"

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Register a new student.
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 302

    # Verify secure password storage in the database.
    with app.app_context():
        student = User.query.filter_by(email=email).first()

        assert student is not None
        assert student.password_hash is not None

        # Verify that the plaintext password is not stored.
        assert student.password_hash != password
        assert password not in student.password_hash

        # Verify that the correct password is accepted.
        assert student.check_password(password) is True

        # Verify that an incorrect password is rejected.
        assert student.check_password("WrongPassword456!") is False


def test_duplicate_email_registration_rejected(app, client):
    """REG-004: Verify that duplicate email registration is rejected."""

    email = "student@example.com"
    original_password = "OriginalPassword123!"
    duplicate_password = "DuplicatePassword456!"

    # Create an existing student account.
    with app.app_context():
        student = User(
            full_name="Original Student",
            email=email,
            role="student",
            status="active"
        )

        student.set_password(original_password)

        db.session.add(student)
        db.session.commit()

        original_id = student.id
        original_hash = student.password_hash

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Attempt to register using the existing email address.
    response = client.post(
        "/register",
        data={
            "full_name": "Duplicate Student",
            "email": email,
            "password": duplicate_password,
            "confirm_password": duplicate_password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that duplicate registration is rejected.
    assert response.status_code == 200
    assert b"An account with this email already exists." in response.data

    # Verify that the original account remains unchanged.
    with app.app_context():
        assert User.query.count() == 1

        student = User.query.filter_by(email=email).first()

        assert student is not None
        assert student.id == original_id
        assert student.full_name == "Original Student"
        assert student.password_hash == original_hash
        assert student.role == "student"
        assert student.status == "active"

        # Verify that the original credentials remain valid.
        assert student.check_password(original_password) is True
        assert student.check_password(duplicate_password) is False

    # Verify that no authenticated session was created.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_invalid_email_registration_rejected(app, client):
    """REG-005: Verify that invalid email addresses are rejected."""

    email = "invalid-email-address"
    password = "TestStudentPassword123!"

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Attempt registration using an invalid email address.
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that server-side validation rejects the email.
    assert response.status_code == 200
    assert b"Invalid email address." in response.data

    # Verify that no account was created.
    with app.app_context():
        assert User.query.count() == 0

    # Verify that no authenticated session was created.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_short_password_registration_rejected(app, client):
    """REG-006: Verify minimum password length enforcement."""

    email = "student@example.com"
    password = "ShortPass1!"

    # Verify that the password is below the minimum length.
    assert len(password) == 11

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Attempt registration using a password below the minimum length.
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that server-side password validation rejects the request.
    assert response.status_code == 200
    assert b"Password must contain between 12 and 128 characters." in response.data

    # Verify that no account was created.
    with app.app_context():
        assert User.query.count() == 0

    # Verify that no authenticated session was created.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_password_confirmation_mismatch_rejected(app, client):
    """REG-007: Verify that mismatched passwords prevent registration."""

    email = "student@example.com"
    password = "TestStudentPassword123!"
    confirm_password = "DifferentPassword456!"

    # Verify that both passwords meet the minimum length.
    assert len(password) >= 12
    assert len(confirm_password) >= 12
    assert password != confirm_password

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Attempt registration using mismatched passwords.
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": confirm_password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify that password confirmation validation rejects the request.
    assert response.status_code == 200
    assert b"Passwords must match." in response.data

    # Verify that no account was created.
    with app.app_context():
        assert User.query.count() == 0

    # Verify that no authenticated session was created.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_missing_required_registration_fields_rejected(app, client):
    """REG-008: Verify that all mandatory registration fields are enforced."""

    password = "TestStudentPassword123!"

    required_fields = [
        "full_name",
        "email",
        "password",
        "confirm_password"
    ]

    for missing_field in required_fields:

        # Obtain a genuine registration CSRF token.
        csrf_token = get_registration_csrf_token(client)

        # Prepare otherwise valid registration details.
        registration_data = {
            "full_name": "Test Student",
            "email": "student@example.com",
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token
        }

        # Remove one mandatory field.
        registration_data.pop(missing_field)

        # Attempt registration with incomplete details.
        response = client.post(
            "/register",
            data=registration_data,
            follow_redirects=False
        )

        # Verify that the incomplete request is rejected.
        assert response.status_code == 200
        assert b"This field is required." in response.data

        # Verify that no account was created.
        with app.app_context():
            assert User.query.count() == 0, (
                f"Account created despite missing {missing_field}"
            )

        # Verify that no authenticated session was created.
        with client.session_transaction() as session:
            assert "_user_id" not in session


def test_registration_without_csrf_token_rejected(app, client):
    """REG-009: Verify that registration requires a valid CSRF token."""

    email = "student@example.com"
    password = "TestStudentPassword123!"

    # Establish a session with a genuine CSRF token.
    csrf_token = get_registration_csrf_token(client)

    assert csrf_token

    # Deliberately omit the CSRF token from the registration request.
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": password
        },
        follow_redirects=False
    )

    # Verify that CSRF protection rejects the request.
    assert response.status_code == 400
    assert b"The CSRF token is missing." in response.data

    # Verify that no account was created.
    with app.app_context():
        assert User.query.count() == 0

    # Verify that no authenticated session was created.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_registration_role_manipulation_prevented(app, client):
    """REG-010: Verify that registration cannot grant administrator privileges."""

    email = "student@example.com"
    password = "TestStudentPassword123!"

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Attempt to manipulate the account role during registration.
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token,
            "role": "admin"
        },
        follow_redirects=False
    )

    # Verify that normal student registration succeeds.
    assert response.status_code == 302
    assert response.headers["Location"] == "/register"

    # Verify that the manipulated role was ignored.
    with app.app_context():
        student = User.query.filter_by(email=email).first()

        assert student is not None
        assert student.role == "student"
        assert student.role != "admin"
        assert student.status == "pending"
        assert student.is_active is False

        # Verify that no administrator account was created.
        assert User.query.filter_by(role="admin").count() == 0
        assert User.query.count() == 1

        # Verify that approval metadata remains unset.
        assert student.approved_by is None
        assert student.approved_at is None

    # Verify that no authenticated session was created.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_registration_status_manipulation_prevented(app, client):
    """REG-011: Verify that registration cannot bypass account approval."""

    email = "student@example.com"
    password = "TestStudentPassword123!"

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Attempt to bypass the account approval process.
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token,
            "status": "active",
            "approved_by": "1",
            "approved_at": "2026-11-24T10:00:00"
        },
        follow_redirects=False
    )

    # Verify that normal registration succeeds.
    assert response.status_code == 302
    assert response.headers["Location"] == "/register"

    # Verify that the manipulated account properties were ignored.
    with app.app_context():
        student = User.query.filter_by(email=email).first()

        assert student is not None
        assert student.role == "student"
        assert student.status == "pending"
        assert student.is_active is False

        # Verify that fabricated approval metadata was ignored.
        assert student.approved_by is None
        assert student.approved_at is None

        # Verify that no active account was created.
        assert User.query.filter_by(status="active").count() == 0
        assert User.query.count() == 1

    # Verify that no authenticated session was created.
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_registration_email_normalisation(app, client):
    """REG-012: Verify that registration normalises email addresses."""

    email = "TestStudent@EXAMPLE.COM"
    expected_email = "teststudent@example.com"
    password = "TestStudentPassword123!"

    # Obtain a genuine registration CSRF token.
    csrf_token = get_registration_csrf_token(client)

    # Register using a mixed-case email address.
    response = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": email,
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    # Verify successful registration.
    assert response.status_code == 302
    assert response.headers["Location"] == "/register"

    # Verify that the email address was normalised.
    with app.app_context():
        student = User.query.filter_by(
            email=expected_email
        ).first()

        assert student is not None
        assert student.email == expected_email
        assert student.email == student.email.lower()

        # Verify that the original mixed-case email was not stored.
        assert User.query.filter_by(email=email).first() is None

        # Verify that account security properties remain correct.
        assert student.role == "student"
        assert student.status == "pending"
        assert User.query.count() == 1

    # Verify that no authenticated session was created.
    with client.session_transaction() as session:
        assert "_user_id" not in session
