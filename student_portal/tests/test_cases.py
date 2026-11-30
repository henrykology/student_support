import pytest

from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import User, SupportCase


def create_test_user(role="student"):
    """Create a synthetic user for case model testing."""

    user = User(
        full_name=f"Test {role.title()}",
        email=f"case-{role}@example.com",
        role=role,
        status="active"
    )

    user.set_password("SyntheticTestPassword123!")

    db.session.add(user)
    db.session.commit()

    return user


def test_valid_support_case_creation(app):
    """CASE-001: Verify valid support case creation and ownership."""

    with app.app_context():

        student = create_test_user()

        case = SupportCase(
            student_id=student.id,
            title="Academic support request",
            description="Synthetic academic support test case."
        )

        db.session.add(case)
        db.session.commit()

        case_id = case.id
        student_id = student.id

        db.session.expire_all()

        saved_case = db.session.get(SupportCase, case_id)

        assert saved_case is not None
        assert saved_case.id == case_id
        assert saved_case.student_id == student_id
        assert saved_case.title == "Academic support request"
        assert saved_case.description == (
            "Synthetic academic support test case."
        )
        assert saved_case.student.id == student_id
        assert saved_case.student.role == "student"
        assert SupportCase.query.count() == 1


def test_support_case_default_status(app):
    """CASE-002: Verify secure default case status."""

    with app.app_context():

        student = create_test_user()

        case = SupportCase(
            student_id=student.id,
            title="Default status test",
            description="Synthetic case for default status verification."
        )

        db.session.add(case)
        db.session.commit()

        case_id = case.id

        db.session.expire_all()

        saved_case = db.session.get(SupportCase, case_id)

        assert saved_case is not None
        assert saved_case.status == "open"


def test_support_case_rejects_missing_owner(app):
    """CASE-003: Reject support cases without student ownership."""

    with app.app_context():

        case = SupportCase(
            student_id=None,
            title="Missing ownership test",
            description="Synthetic case without a student owner."
        )

        db.session.add(case)

        with pytest.raises(IntegrityError) as error:
            db.session.commit()

        db.session.rollback()

        assert "NOT NULL constraint failed" in str(error.value.orig)
        assert "support_cases.student_id" in str(error.value.orig)

        assert SupportCase.query.count() == 0


def test_support_case_rejects_invalid_status(app):
    """CASE-004: Reject unsupported case lifecycle status."""

    with app.app_context():

        student = create_test_user()

        case = SupportCase(
            student_id=student.id,
            title="Invalid status test",
            description="Synthetic case with an unsupported status.",
            status="invalid_status"
        )

        db.session.add(case)

        with pytest.raises(IntegrityError) as error:
            db.session.commit()

        db.session.rollback()

        assert "CHECK constraint failed" in str(error.value.orig)
        assert "ck_support_case_status" in str(error.value.orig)

        assert SupportCase.query.count() == 0


def test_sqlite_foreign_key_enforcement(app):
    """CASE-005: Verify SQLite foreign key enforcement."""

    with app.app_context():

        enforcement = db.session.execute(
            text("PRAGMA foreign_keys")
        ).scalar()

        assert enforcement == 1, (
            "SQLite foreign key enforcement must be enabled."
        )


def test_support_case_rejects_nonexistent_student(app):
    """CASE-006: Reject nonexistent student references."""

    with app.app_context():

        nonexistent_student_id = 999999

        assert db.session.get(
            User, nonexistent_student_id
        ) is None

        case = SupportCase(
            student_id=nonexistent_student_id,
            title="Invalid student reference test",
            description="Synthetic case referencing a nonexistent student."
        )

        db.session.add(case)

        with pytest.raises(IntegrityError) as error:
            db.session.commit()

        db.session.rollback()

        assert "FOREIGN KEY constraint failed" in str(error.value.orig)

        assert SupportCase.query.count() == 0


def test_support_case_rejects_nonexistent_staff(app):
    """CASE-007: Reject nonexistent staff references."""

    with app.app_context():

        student = create_test_user()

        nonexistent_staff_id = 999999

        assert db.session.get(
            User, nonexistent_staff_id
        ) is None

        case = SupportCase(
            student_id=student.id,
            assigned_to=nonexistent_staff_id,
            title="Invalid staff assignment test",
            description="Synthetic case assigned to a nonexistent user."
        )

        db.session.add(case)

        with pytest.raises(IntegrityError) as error:
            db.session.commit()

        db.session.rollback()

        assert "FOREIGN KEY constraint failed" in str(error.value.orig)

        assert SupportCase.query.count() == 0
        assert User.query.count() == 1


def test_support_case_allows_optional_assignment(app):
    """CASE-008: Verify support cases can remain unassigned."""

    with app.app_context():

        student = create_test_user()

        case = SupportCase(
            student_id=student.id,
            title="Unassigned support case",
            description="Synthetic case awaiting staff assignment."
        )

        db.session.add(case)
        db.session.commit()

        case_id = case.id

        db.session.expire_all()

        saved_case = db.session.get(SupportCase, case_id)

        assert saved_case is not None
        assert saved_case.assigned_to is None
        assert saved_case.assignee is None
        assert saved_case.status == "open"
        assert saved_case.student_id == student.id
        assert SupportCase.query.count() == 1


def test_support_case_valid_staff_assignment(app):
    """CASE-009: Verify valid staff assignment."""

    with app.app_context():

        student = create_test_user(role="student")
        staff = create_test_user(role="staff")

        case = SupportCase(
            student_id=student.id,
            title="Staff assignment test",
            description="Synthetic case for staff assignment verification."
        )

        db.session.add(case)
        db.session.commit()

        case_id = case.id
        student_id = student.id
        staff_id = staff.id

        assert case.assigned_to is None

        case.assigned_to = staff_id

        db.session.commit()
        db.session.expire_all()

        saved_case = db.session.get(SupportCase, case_id)

        assert saved_case is not None
        assert saved_case.assigned_to == staff_id
        assert saved_case.assignee.id == staff_id
        assert saved_case.assignee.role == "staff"
        assert saved_case.student_id == student_id
        assert saved_case.student.id == student_id
        assert saved_case.status == "open"

        assert saved_case in staff.assigned_support_cases
        assert saved_case in student.support_cases

        assert SupportCase.query.count() == 1


def test_support_case_timestamp_management(app):
    """CASE-010: Verify creation and modification timestamps."""

    with app.app_context():

        student = create_test_user()

        before_creation = datetime.now(timezone.utc)

        case = SupportCase(
            student_id=student.id,
            title="Timestamp verification test",
            description="Synthetic case for timestamp verification."
        )

        db.session.add(case)
        db.session.commit()

        after_creation = datetime.now(timezone.utc)

        case_id = case.id

        db.session.expire_all()

        saved_case = db.session.get(SupportCase, case_id)

        assert saved_case.created_at is not None
        assert saved_case.updated_at is not None

        original_created_at = saved_case.created_at.replace(
            tzinfo=timezone.utc
        )

        original_updated_at = saved_case.updated_at.replace(
            tzinfo=timezone.utc
        )

        assert (
            before_creation
            <= original_created_at
            <= after_creation
        )

        assert (
            original_created_at
            <= original_updated_at
            <= after_creation
        )

        before_update = datetime.now(timezone.utc)

        saved_case.status = "in_progress"

        db.session.commit()

        after_update = datetime.now(timezone.utc)

        db.session.expire_all()

        updated_case = db.session.get(SupportCase, case_id)

        assert updated_case.status == "in_progress"

        assert updated_case.created_at.replace(
            tzinfo=timezone.utc
        ) == original_created_at

        new_updated_at = updated_case.updated_at.replace(
            tzinfo=timezone.utc
        )

        assert new_updated_at > original_updated_at

        assert (
            before_update
            <= new_updated_at
            <= after_update
        )


@pytest.mark.parametrize("referenced_role", ["student", "staff"])
def test_support_case_restricts_user_deletion(app, referenced_role):
    """CASE-011: Prevent deletion of referenced user accounts."""

    with app.app_context():

        student = create_test_user(role="student")
        staff = create_test_user(role="staff")

        case = SupportCase(
            student_id=student.id,
            assigned_to=staff.id,
            title="Restricted deletion test",
            description="Synthetic case for deletion protection."
        )

        db.session.add(case)
        db.session.commit()

        case_id = case.id
        student_id = student.id
        staff_id = staff.id

        target_user = (
            student if referenced_role == "student" else staff
        )

        db.session.delete(target_user)

        with pytest.raises(IntegrityError) as error:
            db.session.commit()

        db.session.rollback()

        assert "FOREIGN KEY constraint failed" in str(error.value.orig)

        saved_case = db.session.get(SupportCase, case_id)

        assert saved_case is not None
        assert saved_case.student_id == student_id
        assert saved_case.assigned_to == staff_id

        assert db.session.get(User, student_id) is not None
        assert db.session.get(User, staff_id) is not None

        assert User.query.count() == 2
        assert SupportCase.query.count() == 1


def test_support_case_safe_representation(app):
    """CASE-012: Verify safe support case object representation."""

    with app.app_context():

        student = create_test_user(role="student")
        staff = create_test_user(role="staff")

        case = SupportCase(
            student_id=student.id,
            assigned_to=staff.id,
            title="Confidential support request",
            description="Synthetic confidential student information."
        )

        db.session.add(case)
        db.session.commit()

        representation = repr(case)

        assert representation == f"<SupportCase id={case.id}>"

        assert case.title not in representation
        assert case.description not in representation
        assert student.email not in representation
        assert student.full_name not in representation
        assert student.password_hash not in representation
        assert staff.email not in representation
        assert staff.full_name not in representation
        assert staff.password_hash not in representation
