
from flask import Blueprint, render_template, redirect, url_for, flash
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
            Length(min=10, message="Password must contain at least 10 characters.")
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
