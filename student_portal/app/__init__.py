import click
import os
import sqlite3

from sqlalchemy import event
from sqlalchemy.engine import Engine

from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from dotenv import load_dotenv
from app.security import role_required
load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """Enforce referential integrity on SQLite connections."""

    if isinstance(dbapi_connection, sqlite3.Connection):
        previous_autocommit = dbapi_connection.autocommit
        dbapi_connection.autocommit = True

        try:
            cursor = dbapi_connection.cursor()

            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

        finally:
            dbapi_connection.autocommit = previous_autocommit


def create_app(test_config=None):
    app = Flask(__name__)

    app.config.from_object("config.Config")

    if test_config is not None:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be configured in .env")

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @app.after_request
    def apply_security_headers(response):
        """Apply security controls to application responses."""

        response.headers["X-Content-Type-Options"] = "nosniff"

        response.headers["X-Frame-Options"] = "DENY"

        response.headers["Referrer-Policy"] = "no-referrer"

        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'none'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self'; "
            "object-src 'none'; "
            "base-uri 'none'; "
            "frame-ancestors 'none'; "
            "form-action 'self'"
        )

        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )

        response.headers["Cache-Control"] = (
            "no-store, no-cache, must-revalidate, private"
        )

        response.headers["Pragma"] = "no-cache"

        if app.config.get("HTTPS_ENABLED"):
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000"
            )

        return response

    @app.route("/")
    def home():
        return render_template("home.html")

    @app.route("/admin")
    @role_required("admin")
    def admin_dashboard():
        return render_template("admin/dashboard.html")

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    from app.models import User
    from app.audit import record_audit

    @app.cli.command("create-admin")
    def create_admin():
        """Create an administrator account securely."""

        full_name = click.prompt("Administrator full name")
        email = click.prompt("Administrator email").strip().lower()

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            raise click.ClickException(
                "An account with this email already exists."
            )

        password = click.prompt(
            "Administrator password",
            hide_input=True,
            confirmation_prompt=True
        )

        if not 12 <= len(password) <= 128:
            raise click.ClickException(
                "Password must contain between 12 and 128 characters."
            )

        admin = User(
            full_name=full_name.strip(),
            email=email,
            role="admin",
            status="active"
        )

        admin.set_password(password)

        db.session.add(admin)
        db.session.flush()

        record_audit(
            action="ADMIN_CREATED",
            target_type="user",
            target_id=admin.id,
            details="Administrator account provisioned through CLI."
        )

        db.session.commit()

        click.echo("Administrator account created successfully.")

    @app.cli.command("create-staff")
    def create_staff():
        """Create a staff account securely."""

        full_name = click.prompt("Staff full name").strip()
        email = click.prompt("Staff email").strip().lower()

        if not full_name or len(full_name) > 150:
            raise click.ClickException(
                "Full name must contain between 1 and 150 characters."
            )

        if not email or len(email) > 150:
            raise click.ClickException(
                "Email must contain between 1 and 150 characters."
            )

        from email_validator import validate_email, EmailNotValidError

        try:
            email = validate_email(
                email,
                check_deliverability=False
            ).normalized.lower()
        except EmailNotValidError:
            raise click.ClickException("Invalid email address.")

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            raise click.ClickException(
                "An account with this email already exists."
            )

        password = click.prompt(
            "Staff password",
            hide_input=True,
            confirmation_prompt=True
        )

        if not 12 <= len(password) <= 128:
            raise click.ClickException(
                "Password must contain between 12 and 128 characters."
            )

        staff = User(
            full_name=full_name,
            email=email,
            role="staff",
            status="active"
        )

        staff.set_password(password)

        db.session.add(staff)
        db.session.flush()

        record_audit(
            action="STAFF_CREATED",
            target_type="user",
            target_id=staff.id,
            details="Staff account provisioned through CLI."
        )

        db.session.commit()

        click.echo("Staff account created successfully.")

    @login_manager.user_loader
    def load_user(user_id):
        """Load only valid and active user accounts."""

        try:
            identifier = int(user_id)
        except (TypeError, ValueError):
            return None

        if not 1 <= identifier <= 9223372036854775807:
            return None

        user = db.session.get(User, identifier)

        if user is None or not user.is_active:
            return None

        return user

    from app.routes.auth import auth
    app.register_blueprint(auth)

    from app.routes.admin import admin
    app.register_blueprint(admin)

    from app.routes.cases import cases
    app.register_blueprint(cases)

    return app
