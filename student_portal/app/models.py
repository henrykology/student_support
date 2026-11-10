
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
        return f"<User {self.email} - {self.role}>"
