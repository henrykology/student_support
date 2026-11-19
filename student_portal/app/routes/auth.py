
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required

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


auth = Blueprint("auth", __name__)


class RegistrationForm(FlaskForm):
    full_name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(max=150)]
    )

    email = StringField(
        "Email Address",
        validators=[DataRequired(), Email(), Length(max=150)]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=12, message="Password must contain at least 12 characters.")
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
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
        validators=[DataRequired(), Email()]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired()]
    )

    submit = SubmitField("Login")


@auth.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        email = form.email.data.strip().lower()

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(form.password.data):
            flash("Invalid email address or password.", "danger")

        elif user.status == "pending":
            flash(
                "Your account is awaiting staff approval.",
                "warning"
            )

        elif user.status == "rejected":
            flash(
                "Your account has not been approved. Please contact support.",
                "danger"
            )

        elif user.status not in ("active", "approved"):
            flash("Your account is not active.", "danger")

        else:
            login_user(user)
            flash("Login successful.", "success")
            return redirect(url_for("home"))

    return render_template("auth/login.html", form=form)


@auth.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
