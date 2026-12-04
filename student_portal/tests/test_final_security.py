
import pytest

from app import db, create_app
from app.models import User, AuditLog
from app.audit import record_audit

from test_case_assignment import (
    TEST_PASSWORD,
    create_test_user,
    create_test_case,
    get_csrf_token,
    login_test_user,
    get_case_snapshot
)


# ==========================================
# 107C: SECURE STAFF ACCOUNT PROVISIONING
# ==========================================


def provision_staff(app, email="new-staff@example.com",
                    name="Test Support Staff",
                    password=TEST_PASSWORD):

    runner = app.test_cli_runner()

    return runner.invoke(
        args=["create-staff"],
        input=f"{name}\n{email}\n{password}\n{password}\n"
    )


def test_staff_cli_creates_active_staff(app):
    """STAFF-001: Trusted CLI creates active staff accounts."""

    result = provision_staff(app)

    assert result.exit_code == 0, result.output

    with app.app_context():
        staff = User.query.filter_by(
            email="new-staff@example.com"
        ).one()

        assert staff.role == "staff"
        assert staff.status == "active"
        assert staff.is_active is True
        assert staff.check_password(TEST_PASSWORD)
        assert staff.password_hash != TEST_PASSWORD
        assert TEST_PASSWORD not in staff.password_hash


def test_staff_cli_rejects_duplicate_email(app):
    """STAFF-002: Duplicate staff accounts are rejected."""

    assert provision_staff(app).exit_code == 0

    result = provision_staff(app)

    assert result.exit_code != 0
    assert "already exists" in result.output

    with app.app_context():
        assert User.query.count() == 1


@pytest.mark.parametrize(
    "password", ["short", "A" * 129]
)
def test_staff_cli_rejects_invalid_password_length(
    app, password
):
    """STAFF-003: Staff password length is enforced."""

    result = provision_staff(app, password=password)

    assert result.exit_code != 0

    with app.app_context():
        assert User.query.count() == 0


def test_staff_cli_rejects_invalid_email(app):
    """STAFF-004: Invalid email addresses are rejected."""

    result = provision_staff(
        app, email="invalid-email"
    )

    assert result.exit_code != 0

    with app.app_context():
        assert User.query.count() == 0


def test_staff_cli_normalises_email(app):
    """STAFF-005: Staff email addresses are normalised."""

    result = provision_staff(
        app, email="Support@EXAMPLE.COM"
    )

    assert result.exit_code == 0, result.output

    with app.app_context():
        staff = User.query.filter_by(
            email="support@example.com"
        ).one()

        assert staff.role == "staff"


def test_staff_cli_rejects_password_mismatch(app):
    """STAFF-006: Password confirmation is enforced."""

    runner = app.test_cli_runner()

    result = runner.invoke(
        args=["create-staff"],
        input=(
            "Test Staff\n"
            "staff@example.com\n"
            "SyntheticPassword123!\n"
            "DifferentPassword456!\n"
        )
    )

    assert result.exit_code != 0

    with app.app_context():
        assert User.query.count() == 0


def test_public_registration_cannot_create_staff(
    app, client
):
    """STAFF-007: Public registration cannot grant staff roles."""

    token = get_csrf_token(client, "/register")

    response = client.post(
        "/register",
        data={
            "full_name": "Synthetic Student",
            "email": "student@example.com",
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            "role": "staff",
            "status": "active",
            "csrf_token": token
        }
    )

    assert response.status_code == 302

    with app.app_context():
        user = User.query.one()

        assert user.role == "student"
        assert user.status == "pending"


# ==========================================
# 107D: SECURITY AUDIT LOGGING
# ==========================================


def test_successful_login_creates_audit_event(app, client):
    """AUD-001: Successful authentication is recorded."""

    user_id = create_test_user(app)

    login_test_user(
        client, "assignment-student@example.com"
    )

    with app.app_context():
        event = AuditLog.query.filter_by(
            action="LOGIN_SUCCESS"
        ).one()

        assert event.actor_id == user_id
        assert event.target_id == user_id
        assert event.outcome == "success"
        assert event.created_at is not None


def test_failed_login_creates_audit_event(app, client):
    """AUD-002: Invalid credentials generate failure events."""

    create_test_user(app)

    token = get_csrf_token(client)

    response = client.post(
        "/login",
        data={
            "email": "assignment-student@example.com",
            "password": "IncorrectPassword123!",
            "csrf_token": token
        }
    )

    assert response.status_code == 200

    with app.app_context():
        event = AuditLog.query.filter_by(
            action="LOGIN_FAILURE"
        ).one()

        assert event.outcome == "failure"
        assert event.actor_id is None


def test_pending_login_creates_denied_event(app, client):
    """AUD-003: Pending account login attempts are recorded."""

    user_id = create_test_user(
        app, status="pending"
    )

    token = get_csrf_token(client)

    response = client.post(
        "/login",
        data={
            "email": "assignment-student@example.com",
            "password": TEST_PASSWORD,
            "csrf_token": token
        }
    )

    assert response.status_code == 200

    with app.app_context():
        event = AuditLog.query.filter_by(
            action="LOGIN_FAILURE"
        ).one()

        assert event.actor_id == user_id
        assert event.outcome == "denied"


def test_logout_creates_audit_event(app, client):
    """AUD-004: Logout operations are recorded."""

    user_id = create_test_user(app)

    login_test_user(
        client, "assignment-student@example.com"
    )

    token = get_csrf_token(client, "/")

    response = client.post(
        "/logout",
        data={"csrf_token": token}
    )

    assert response.status_code == 302

    with app.app_context():
        event = AuditLog.query.filter_by(
            action="LOGOUT"
        ).one()

        assert event.actor_id == user_id
        assert event.outcome == "success"


def test_registration_creates_audit_event(app, client):
    """AUD-005: Student registration is recorded."""

    token = get_csrf_token(client, "/register")

    response = client.post(
        "/register",
        data={
            "full_name": "Synthetic Student",
            "email": "audit-student@example.com",
            "password": TEST_PASSWORD,
            "confirm_password": TEST_PASSWORD,
            "csrf_token": token
        }
    )

    assert response.status_code == 302

    with app.app_context():
        student = User.query.one()

        event = AuditLog.query.filter_by(
            action="STUDENT_REGISTERED"
        ).one()

        assert event.target_id == student.id
        assert event.target_type == "user"
        assert event.outcome == "success"


def test_approval_creates_audit_event(app, client):
    """AUD-006: Account approval records actor and target."""

    admin_id = create_test_user(app, role="admin")

    student_id = create_test_user(
        app, status="pending"
    )

    login_test_user(
        client, "assignment-admin@example.com"
    )

    token = get_csrf_token(client, "/admin/users")

    response = client.post(
        f"/admin/users/{student_id}/approve",
        data={"csrf_token": token}
    )

    assert response.status_code == 302

    with app.app_context():
        event = AuditLog.query.filter_by(
            action="STUDENT_APPROVED"
        ).one()

        assert event.actor_id == admin_id
        assert event.target_id == student_id
        assert event.outcome == "success"


def test_staff_provisioning_creates_audit_event(app):
    """AUD-007: Trusted staff provisioning is recorded."""

    result = provision_staff(app)

    assert result.exit_code == 0, result.output

    with app.app_context():
        staff = User.query.one()

        event = AuditLog.query.filter_by(
            action="STAFF_CREATED"
        ).one()

        assert event.target_id == staff.id
        assert event.target_type == "user"
        assert event.actor_id is None


def test_case_creation_creates_audit_event(app, client):
    """AUD-008: Case creation is recorded."""

    student_id = create_test_user(app)

    login_test_user(
        client, "assignment-student@example.com"
    )

    token = get_csrf_token(client, "/cases/create")

    response = client.post(
        "/cases/create",
        data={
            "title": "Synthetic Support Request",
            "description": "Synthetic confidential description.",
            "csrf_token": token
        }
    )

    assert response.status_code == 302

    with app.app_context():
        event = AuditLog.query.filter_by(
            action="CASE_CREATED"
        ).one()

        assert event.actor_id == student_id
        assert event.target_type == "support_case"
        assert event.target_id is not None
        assert event.outcome == "success"


def test_case_assignment_and_reassignment_audited(
    app, client
):
    """AUD-009: Assignment and reassignment are recorded."""

    admin_id = create_test_user(app, role="admin")
    student_id = create_test_user(app)

    first_staff = create_test_user(
        app, role="staff", email="first@example.com"
    )

    second_staff = create_test_user(
        app, role="staff", email="second@example.com"
    )

    case_id = create_test_case(app, student_id)

    login_test_user(
        client, "assignment-admin@example.com"
    )

    path = f"/admin/cases/{case_id}"

    for staff_id in [first_staff, second_staff]:
        token = get_csrf_token(client, path)

        response = client.post(
            f"{path}/assign",
            data={
                "staff_id": staff_id,
                "csrf_token": token
            }
        )

        assert response.status_code == 302

    with app.app_context():
        for action in ["CASE_ASSIGNED", "CASE_REASSIGNED"]:

            event = AuditLog.query.filter_by(
                action=action
            ).one()

            assert event.actor_id == admin_id
            assert event.target_id == case_id
            assert event.outcome == "success"


def test_status_transition_creates_audit_event(
    app, client
):
    """AUD-010: Lifecycle transitions are recorded."""

    student_id = create_test_user(app)
    staff_id = create_test_user(app, role="staff")

    case_id = create_test_case(
        app, student_id, assigned_to=staff_id
    )

    login_test_user(
        client, "assignment-staff@example.com"
    )

    token = get_csrf_token(
        client, f"/cases/staff/{case_id}"
    )

    response = client.post(
        f"/cases/{case_id}/status",
        data={
            "status": "in_progress",
            "csrf_token": token
        }
    )

    assert response.status_code == 302

    with app.app_context():
        event = AuditLog.query.filter_by(
            action="CASE_STATUS_UPDATED"
        ).one()

        assert event.actor_id == staff_id
        assert event.target_id == case_id
        assert "open" in event.details
        assert "in_progress" in event.details


def test_role_denial_creates_audit_event(app, client):
    """AUD-011: Role-based access denials are recorded."""

    student_id = create_test_user(app)

    login_test_user(
        client, "assignment-student@example.com"
    )

    response = client.get("/admin/cases")

    assert response.status_code == 403

    with app.app_context():
        event = AuditLog.query.filter_by(
            action="ACCESS_DENIED"
        ).one()

        assert event.actor_id == student_id
        assert event.outcome == "denied"


@pytest.mark.parametrize("role", ["student", "staff"])
def test_non_admin_cannot_view_audit_logs(
    app, client, role
):
    """AUD-012: Audit logs are administrator-only."""

    create_test_user(app, role=role)

    login_test_user(
        client, f"assignment-{role}@example.com"
    )

    assert client.get(
        "/admin/audit-logs"
    ).status_code == 403


def test_anonymous_cannot_view_audit_logs(client):
    """AUD-013: Anonymous audit access is rejected."""

    response = client.get("/admin/audit-logs")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_admin_can_view_audit_logs(app, client):
    """AUD-014: Administrators can review audit records."""

    create_test_user(app, role="admin")

    login_test_user(
        client, "assignment-admin@example.com"
    )

    response = client.get("/admin/audit-logs")

    assert response.status_code == 200
    assert b"LOGIN_SUCCESS" in response.data


def test_audit_view_rejects_post(app, client):
    """AUD-015: Audit viewer does not accept POST."""

    create_test_user(app, role="admin")

    login_test_user(
        client, "assignment-admin@example.com"
    )

    token = get_csrf_token(client, "/")

    response = client.post(
        "/admin/audit-logs",
        data={"csrf_token": token}
    )

    assert response.status_code == 405


def test_audit_excludes_credentials_and_case_content(
    app, client
):
    """AUD-016: Sensitive values are excluded from tested events."""

    create_test_user(app)

    login_test_user(
        client, "assignment-student@example.com"
    )

    token = get_csrf_token(client, "/cases/create")

    confidential_text = "ConfidentialSyntheticMarker123"

    response = client.post(
        "/cases/create",
        data={
            "title": "Synthetic Support Request",
            "description": confidential_text,
            "csrf_token": token
        }
    )

    assert response.status_code == 302

    with app.app_context():
        user = User.query.one()

        events = AuditLog.query.all()

        assert len(events) >= 2

        for event in events:
            stored = f"{event.action} {event.details}"

            assert TEST_PASSWORD not in stored
            assert user.password_hash not in stored
            assert token not in stored
            assert confidential_text not in stored


@pytest.mark.parametrize(
    "arguments",
    [
        {"action": "INVALID_ACTION"},
        {"action": "LOGIN_SUCCESS", "outcome": "invalid"},
        {"action": "LOGIN_SUCCESS", "target_type": "invalid"},
        {"action": "LOGIN_SUCCESS", "details": "A" * 256}
    ]
)
def test_audit_rejects_invalid_event_data(app, arguments):
    """AUD-017: Structured audit event validation."""

    with app.app_context():

        with pytest.raises(ValueError):
            record_audit(**arguments)

        assert AuditLog.query.count() == 0


def test_audit_event_rollback(app):
    """AUD-018: Audit events participate in transactions."""

    with app.app_context():
        record_audit(action="LOGIN_FAILURE")

        db.session.flush()

        assert AuditLog.query.count() == 1

        db.session.rollback()

        assert AuditLog.query.count() == 0


def test_audit_pagination(app, client):
    """AUD-019: Audit records are paginated."""

    create_test_user(app, role="admin")

    with app.app_context():

        for number in range(55):
            record_audit(
                action="LOGIN_FAILURE",
                outcome="failure",
                details=f"Synthetic event {number}"
            )

        db.session.commit()

    login_test_user(
        client, "assignment-admin@example.com"
    )

    first = client.get("/admin/audit-logs?page=1")
    second = client.get("/admin/audit-logs?page=2")

    assert first.status_code == 200
    assert second.status_code == 200
    assert b"Page 1 of 2" in first.data
    assert b"Page 2 of 2" in second.data


@pytest.mark.parametrize("page", ["0", "-1", "100001"])
def test_invalid_audit_page_rejected(app, client, page):
    """AUD-020: Invalid pagination ranges are rejected."""

    create_test_user(app, role="admin")

    login_test_user(
        client, "assignment-admin@example.com"
    )

    assert client.get(
        f"/admin/audit-logs?page={page}"
    ).status_code == 400


# ==========================================
# 107E: APPLICATION SECURITY HARDENING
# ==========================================


def test_debug_disabled(app):
    """HARD-001: Debug mode is disabled."""

    assert app.config["DEBUG"] is False


@pytest.mark.parametrize(
    "path", ["/", "/login", "/register", "/missing-page"]
)
def test_security_response_headers(client, path):
    """HARD-002: Security headers protect normal and error pages."""

    response = client.get(path)

    headers = response.headers

    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "no-referrer"

    csp = headers["Content-Security-Policy"]

    assert "script-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "object-src 'none'" in csp

    assert "no-store" in headers["Cache-Control"]
    assert "private" in headers["Cache-Control"]


def test_authenticated_session_cookie_security(app, client):
    """HARD-003: Authentication cookies have security attributes."""

    create_test_user(app)

    response = login_test_user(
        client, "assignment-student@example.com"
    )

    cookies = response.headers.getlist("Set-Cookie")

    session_cookie = next(
        cookie for cookie in cookies
        if cookie.startswith(
            app.config["SESSION_COOKIE_NAME"] + "="
        )
    )

    assert "HttpOnly" in session_cookie
    assert "SameSite=Lax" in session_cookie
    assert "Expires=" in session_cookie

    with client.session_transaction() as session:
        assert session.permanent is True


def test_oversized_request_rejected(app, client):
    """HARD-004: Oversized request bodies are rejected."""

    response = client.post(
        "/register",
        data={"full_name": "A" * 70000}
    )

    assert response.status_code == 413

    with app.app_context():
        assert User.query.count() == 0


@pytest.mark.parametrize(
    "identifier", [0, 9223372036854775808]
)
def test_out_of_range_case_identifiers(
    app, client, identifier
):
    """HARD-005: Unsupported database identifiers are rejected."""

    create_test_user(app, role="admin")

    login_test_user(
        client, "assignment-admin@example.com"
    )

    response = client.get(
        f"/admin/cases/{identifier}"
    )

    assert response.status_code == 404


def test_user_representation_excludes_email(app):
    """HARD-007: User representation minimises personal data."""

    user_id = create_test_user(app)

    with app.app_context():
        user = db.session.get(User, user_id)

        assert user.email not in repr(user)
        assert user.password_hash not in repr(user)


def test_registration_rejects_oversized_password(
    app, client
):
    """HARD-008: Maximum password length is enforced."""

    token = get_csrf_token(client, "/register")

    password = "A" * 129

    response = client.post(
        "/register",
        data={
            "full_name": "Synthetic Student",
            "email": "student@example.com",
            "password": password,
            "confirm_password": password,
            "csrf_token": token
        }
    )

    assert response.status_code == 200

    assert (
        b"Password must contain between 12 and 128 characters."
        in response.data
    )

    with app.app_context():
        assert User.query.count() == 0


def test_inactive_account_loses_session_access(
    app, client
):
    """HARD-009: Deactivated accounts lose protected access."""

    user_id = create_test_user(app)

    login_test_user(
        client, "assignment-student@example.com"
    )

    assert client.get("/cases/").status_code == 200

    with app.app_context():
        user = db.session.get(User, user_id)
        user.status = "inactive"
        db.session.commit()

    response = client.get("/cases/")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_authenticated_pages_prevent_caching(app, client):
    """HARD-010: Protected pages disable sensitive caching."""

    create_test_user(app, role="admin")

    login_test_user(
        client, "assignment-admin@example.com"
    )

    response = client.get("/admin/audit-logs")

    assert response.status_code == 200
    assert "no-store" in response.headers["Cache-Control"]
    assert "no-cache" in response.headers["Cache-Control"]


def test_csrf_expiry_configuration(app):
    """HARD-011: CSRF expiry uses integer seconds."""

    assert type(app.config["WTF_CSRF_TIME_LIMIT"]) is int
    assert app.config["WTF_CSRF_TIME_LIMIT"] == 3600


def test_session_lifetime_configuration(app):
    """HARD-012: Session lifetime is limited."""

    assert (
        app.config["PERMANENT_SESSION_LIFETIME"]
        .total_seconds() == 1800
    )

    assert app.config["SESSION_REFRESH_EACH_REQUEST"] is False


def test_https_security_configuration(app):
    """HARD-013: HTTPS configuration enables secure cookies and HSTS."""

    secure_app = create_app({
        "TESTING": True,
        "SECRET_KEY": app.config["SECRET_KEY"],
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "HTTPS_ENABLED": True,
        "SESSION_COOKIE_SECURE": True,
        "REMEMBER_COOKIE_SECURE": True
    })

    with secure_app.app_context():
        db.create_all()

    try:
        secure_client = secure_app.test_client()

        response = secure_client.get(
            "/login", base_url="https://localhost"
        )

        assert response.status_code == 200

        assert response.headers[
            "Strict-Transport-Security"
        ] == "max-age=31536000"

        cookies = response.headers.getlist("Set-Cookie")

        assert any(
            "Secure" in cookie
            for cookie in cookies
        )

    finally:
        with secure_app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
