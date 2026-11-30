from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length

from app import db
from app.models import SupportCase
from app.security import role_required


cases = Blueprint("cases", __name__, url_prefix="/cases")


class CaseCreationForm(FlaskForm):
    """Validate student support case submissions."""

    title = StringField(
        "Case Title",
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired(),
            Length(
                min=5,
                max=150,
                message="Title must contain between 5 and 150 characters."
            )
        ]
    )

    description = TextAreaField(
        "Case Description",
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired(),
            Length(
                min=10,
                max=5000,
                message="Description must contain between 10 and 5000 characters."
            )
        ]
    )

    submit = SubmitField("Submit Support Case")


@cases.route("/create", methods=["GET", "POST"])
@role_required("student")
def create_case():
    """Allow authenticated students to create support cases securely."""

    form = CaseCreationForm()

    if form.validate_on_submit():

        support_case = SupportCase(
            student_id=current_user.id,
            title=form.title.data,
            description=form.description.data,
            status="open",
            assigned_to=None
        )

        db.session.add(support_case)
        db.session.commit()

        flash(
            "Support case submitted successfully.",
            "success"
        )

        return redirect(url_for("cases.create_case"))

    return render_template(
        "cases/create.html",
        form=form
    )


@cases.route("/", methods=["GET"])
@role_required("student")
def list_cases():
    """Display only support cases owned by the authenticated student."""

    student_cases = SupportCase.query.filter_by(
        student_id=current_user.id
    ).order_by(
        SupportCase.created_at.desc(),
        SupportCase.id.desc()
    ).all()

    return render_template(
        "cases/list.html",
        student_cases=student_cases
    )


@cases.route("/<int:case_id>", methods=["GET"])
@role_required("student")
def view_case(case_id):
    """Allow students to view only their own support cases."""

    support_case = SupportCase.query.filter_by(
        id=case_id,
        student_id=current_user.id
    ).first_or_404()

    return render_template(
        "cases/detail.html",
        support_case=support_case
    )
