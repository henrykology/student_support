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

        if len(password) < 12:
            raise click.ClickException(
                "Password must contain at least 12 characters."
            )

        admin = User(
            full_name=full_name.strip(),
            email=email,
            role="admin",
            status="active"
        )

        admin.set_password(password)

        db.session.add(admin)
        db.session.commit()

        click.echo("Administrator account created successfully.")

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.routes.auth import auth
    app.register_blueprint(auth)

    from app.routes.admin import admin
    app.register_blueprint(admin)

    from app.routes.cases import cases
    app.register_blueprint(cases)

    return app
