from flask import Blueprint, render_template, redirect, url_for, flash, session, current_app
from flask_login import login_user, logout_user, login_required, current_user

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    EqualTo
)

from app import db
from app.models import User
from app.audit import record_audit
from app.login_security import (
    get_attempt_state,
    is_locked,
    register_failure,
    reset_attempts,
    verify_unknown_password
)

auth = Blueprint("auth", __name__)


class RegistrationForm(FlaskForm):

    full_name = StringField(
        "Full Name",
        validators=[
            DataRequired(),
            Length(max=150)
        ]
    )

    email = StringField(
        "Email Address",
        validators=[
            DataRequired(),
            Email(),
            Length(max=150)
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(
                min=12,
                max=128,
                message="Password must contain between 12 and 128 characters."
            )
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            Length(max=128),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    submit = SubmitField("Register")


@auth.route("/register", methods=["GET", "POST"])
def register():
    form = RegistrationForm()

    if form.validate_on_submit():
        email = form.email.data.strip().lower()

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("An account with this email already exists.", "danger")
            return render_template("auth/register.html", form=form)

        student = User(
            full_name=form.full_name.data.strip(),
            email=email,
            role="student",
            status="pending"
        )

        student.set_password(form.password.data)

        db.session.add(student)
        db.session.flush()

        record_audit(
            action="STUDENT_REGISTERED",
            target_type="user",
            target_id=student.id,
            details="Student account registered with pending status."
        )

        db.session.commit()

        flash(
            "Registration successful. Your account is awaiting staff approval.",
            "success"
        )

        return redirect(url_for("auth.register"))

    return render_template("auth/register.html", form=form)


class LoginForm(FlaskForm):

    email = StringField(
        "Email Address",
        validators=[
            DataRequired(),
            Email(),
            Length(max=150)
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(max=128)
        ]
    )

    submit = SubmitField("Login")


@auth.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate users with persistent failed-attempt protection."""

    form = LoginForm()

    if form.validate_on_submit():
        email = form.email.data.strip().lower()

        attempt = get_attempt_state(email)

        lockout_minutes = (
            current_app.config["LOGIN_LOCKOUT_SECONDS"] + 59
        ) // 60

        # Reject further authentication while lockout is active.
        if is_locked(attempt):
            record_audit(
                action="LOGIN_LOCKOUT_DENIED",
                outcome="denied",
                details="Authentication denied during temporary lockout."
            )

            db.session.commit()

            flash(
                "Login temporarily locked. Please try again later.",
                "danger"
            )

            return render_template("auth/login.html", form=form)

        user = User.query.filter_by(email=email).first()

        if user is None:
            verify_unknown_password(form.password.data)
            valid_password = False
        else:
            valid_password = user.check_password(form.password.data)

        if not valid_password:
            remaining = register_failure(attempt)

            record_audit(
                action="LOGIN_FAILURE",
                outcome="failure",
                details="Invalid credentials."
            )

            if remaining == 0:
                record_audit(
                    action="LOGIN_LOCKED",
                    outcome="denied",
                    details="Maximum failed login attempts reached."
                )

                flash(
                    "Invalid email address or password. "
                    "Maximum login attempts reached. "
                    f"Login is temporarily locked for {lockout_minutes} minutes.",
                    "danger"
                )

            elif remaining == 1:
                flash(
                    "Invalid email address or password. "
                    "Warning: only 1 login attempt remaining "
                    "before temporary lockout.",
                    "danger"
                )

            else:
                flash(
                    "Invalid email address or password. "
                    f"You have {remaining} login attempts remaining.",
                    "warning"
                )

        else:
            # Valid credentials reset password failures, but do not
            # override account approval or administrative restrictions.
            reset_attempts(attempt)

            if user.status == "pending":
                record_audit(
                    action="LOGIN_FAILURE",
                    actor_id=user.id,
                    outcome="denied",
                    details="Account pending approval."
                )

                flash(
                    "Your account is awaiting staff approval.",
                    "warning"
                )

            elif user.status == "rejected":
                record_audit(
                    action="LOGIN_FAILURE",
                    actor_id=user.id,
                    outcome="denied",
                    details="Account rejected."
                )

                flash(
                    "Your account has not been approved. Please contact support.",
                    "danger"
                )

            elif not user.is_active:
                record_audit(
                    action="LOGIN_FAILURE",
                    actor_id=user.id,
                    outcome="denied",
                    details="Account inactive."
                )

                flash("Your account is not active.", "danger")

            else:
                record_audit(
                    action="LOGIN_SUCCESS",
                    actor_id=user.id,
                    target_type="user",
                    target_id=user.id,
                    details="Credentials verified and account authorised."
                )

                db.session.commit()

                login_user(user)
                session.permanent = True

                flash("Login successful.", "success")
                return redirect(url_for("home"))

        db.session.commit()

    return render_template("auth/login.html", form=form)


@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    record_audit(
        action="LOGOUT",
        actor_id=current_user.id,
        target_type="user",
        target_id=current_user.id,
        details="User initiated logout."
    )

    db.session.commit()

    logout_user()

    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
