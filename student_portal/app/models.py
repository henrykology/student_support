
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from app import db


class User(UserMixin, db.Model):

    __tablename__ = "users"

    # Account identification
    id = db.Column(db.Integer, primary_key=True)

    full_name = db.Column(
        db.String(150),
        nullable=False
    )

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False,
        index=True
    )

    # Password security
    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    # User roles: admin, staff, student
    role = db.Column(
        db.String(20),
        nullable=False
    )

    # Account status: active, pending, approved, rejected
    status = db.Column(
        db.String(20),
        nullable=False,
        default="pending"
    )

    # Account creation date
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Student approval records
    approved_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    approved_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    approver = db.relationship(
        "User",
        remote_side=[id],
        foreign_keys=[approved_by],
        backref="approved_accounts"
    )

    # Password hashing
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    # Password verification
    def check_password(self, password):
        return check_password_hash(
            self.password_hash,
            password
        )

    # Flask-Login account access control
    @property
    def is_active(self):
        return self.status in ("active", "approved")

    def __repr__(self):
        return f"<User id={self.id}>"


class SupportCase(db.Model):

    __tablename__ = "support_cases"

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('open', 'in_progress', 'resolved')",
            name="ck_support_case_status"
        ),
    )

    # Unique case identification
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Student ownership
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    # Optional staff assignment
    assigned_to = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
        index=True
    )

    # Case information
    title = db.Column(
        db.String(150),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    # Case lifecycle status
    status = db.Column(
        db.String(20),
        nullable=False,
        default="open",
        server_default="open"
    )

    # Case creation timestamp
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Last modification timestamp
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationship with the student owner
    student = db.relationship(
        "User",
        foreign_keys=[student_id],
        backref=db.backref(
            "support_cases",
            passive_deletes="all"
        )
    )

    # Relationship with the assigned staff member
    assignee = db.relationship(
        "User",
        foreign_keys=[assigned_to],
        backref=db.backref(
            "assigned_support_cases",
            passive_deletes="all"
        )
    )

    def __repr__(self):
        return f"<SupportCase id={self.id}>"


class AuditLog(db.Model):
    """Store structured security audit events."""

    __tablename__ = "audit_logs"

    __table_args__ = (
        db.CheckConstraint(
            "outcome IN ('success', 'failure', 'denied')",
            name="ck_audit_log_outcome"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    actor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
        index=True
    )

    action = db.Column(
        db.String(50),
        nullable=False,
        index=True
    )

    target_type = db.Column(
        db.String(30),
        nullable=True
    )

    target_id = db.Column(
        db.Integer,
        nullable=True
    )

    outcome = db.Column(
        db.String(20),
        nullable=False
    )

    details = db.Column(
        db.String(255),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )

    actor = db.relationship(
        "User",
        foreign_keys=[actor_id]
    )

    def __repr__(self):
        return f"<AuditLog id={self.id}>"


class LoginAttempt(db.Model):
    """Persist authentication failures independently of account status."""

    __tablename__ = "login_attempts"

    __table_args__ = (
        db.CheckConstraint(
            "failed_attempts >= 0",
            name="ck_login_attempt_count"
        ),
    )

    # Keyed digest avoids storing raw submitted email addresses.
    identifier_key = db.Column(
        db.String(64),
        primary_key=True
    )

    failed_attempts = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    # UTC Unix timestamp avoids SQLite timezone ambiguity.
    locked_until = db.Column(
        db.Integer,
        nullable=True
    )

    def __repr__(self):
        return "<LoginAttempt>"
