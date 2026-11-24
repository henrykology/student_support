from app.models import User


def test_password_is_hashed():
    """Verify that passwords are never stored as plaintext."""

    user = User(
        full_name="Test Student",
        email="student@example.com",
        role="student",
        status="pending"
    )

    password = "TestPassword123!"
    user.set_password(password)

    assert user.password_hash is not None
    assert user.password_hash != password


def test_correct_password_is_accepted():
    """Verify that a correct password passes validation."""

    user = User(
        full_name="Test Student",
        email="student@example.com",
        role="student",
        status="active"
    )

    password = "TestPassword123!"
    user.set_password(password)

    assert user.check_password(password) is True


def test_incorrect_password_is_rejected():
    """Verify that an incorrect password fails validation."""

    user = User(
        full_name="Test Student",
        email="student@example.com",
        role="student",
        status="active"
    )

    user.set_password("TestPassword123!")

    assert user.check_password("WrongPassword456!") is False


def test_identical_passwords_generate_different_hashes():
    """Verify that identical passwords produce different hashes."""

    user_one = User(
        full_name="Test Student One",
        email="student1@example.com",
        role="student",
        status="active"
    )

    user_two = User(
        full_name="Test Student Two",
        email="student2@example.com",
        role="student",
        status="active"
    )

    password = "TestPassword123!"

    user_one.set_password(password)
    user_two.set_password(password)

    assert user_one.password_hash != user_two.password_hash
    assert user_one.check_password(password) is True
    assert user_two.check_password(password) is True


def test_pending_student_is_not_active():
    """Verify that pending student accounts are inactive."""

    user = User(
        full_name="Pending Student",
        email="pending@example.com",
        role="student",
        status="pending"
    )

    assert user.is_active is False


def test_active_student_is_active():
    """Verify that active student accounts are recognised."""

    user = User(
        full_name="Active Student",
        email="active@example.com",
        role="student",
        status="active"
    )

    assert user.is_active is True
