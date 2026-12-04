from flask import Blueprint, render_template, redirect, url_for, flash, abort, request
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length

from app import db
from app.models import SupportCase, AuditLog
from sqlalchemy import func
from app.security import role_required, validate_database_id
from app.audit import record_audit

cases = Blueprint("cases", __name__, url_prefix="/cases")


def next_case_id():
    """
    Allocate a case ID above existing and historically audited IDs.

    This prevents sequential identifier reuse after case deletion
    while historical audit records remain available.

    Concurrent allocation is not guaranteed to be collision-free.
    A database-managed sequence is recommended for production.
    """

    highest_case_id = db.session.query(
        func.max(SupportCase.id)
    ).scalar() or 0

    highest_audit_id = db.session.query(
        func.max(AuditLog.target_id)
    ).filter(
        AuditLog.target_type == "support_case"
    ).scalar() or 0

    return max(highest_case_id, highest_audit_id) + 1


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
            id=next_case_id(),
            student_id=current_user.id,
            title=form.title.data,
            description=form.description.data,
            status="open",
            assigned_to=None
        )

        db.session.add(support_case)
        db.session.flush()

        record_audit(
            action="CASE_CREATED",
            actor_id=current_user.id,
            target_type="support_case",
            target_id=support_case.id,
            details="Support case created with open status."
        )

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
    validate_database_id(case_id)
    """Allow students to view only their own support cases."""

    support_case = SupportCase.query.filter_by(
        id=case_id,
        student_id=current_user.id
    ).first_or_404()

    return render_template(
        "cases/detail.html",
        support_case=support_case
    )


@cases.route("/staff", methods=["GET"])
@role_required("staff")
def staff_cases():
    """Display only cases assigned to the authenticated staff member."""

    assigned_cases = SupportCase.query.filter_by(
        assigned_to=current_user.id
    ).order_by(
        SupportCase.created_at.desc(),
        SupportCase.id.desc()
    ).all()

    return render_template(
        "cases/staff_list.html",
        assigned_cases=assigned_cases
    )


@cases.route("/staff/<int:case_id>", methods=["GET"])
@role_required("staff")
def staff_view_case(case_id):
    validate_database_id(case_id)
    """Allow staff to view only cases assigned to them."""

    support_case = SupportCase.query.filter_by(
        id=case_id,
        assigned_to=current_user.id
    ).first_or_404()

    return render_template(
        "cases/staff_detail.html",
        support_case=support_case
    )


@cases.route("/<int:case_id>/status", methods=["POST"])
@role_required("staff", "admin")
def update_status(case_id):
    """Enforce authorised and valid case lifecycle transitions."""

    validate_database_id(case_id)

    case_query = SupportCase.query.filter_by(id=case_id)

    # Role membership alone does not authorise access to every case.
    # Staff may modify only cases currently assigned to them.
    if current_user.role == "staff":
        case_query = case_query.filter_by(
            assigned_to=current_user.id
        )

    support_case = case_query.first_or_404()

    requested_status = request.form.get("status")

    allowed_transitions = {
        "open": "in_progress",
        "in_progress": "resolved"
    }

    if requested_status not in ("in_progress", "resolved"):
        abort(400)

    expected_status = allowed_transitions.get(
        support_case.status
    )

    if requested_status != expected_status:
        abort(409)
    # Recheck the original status and authorised query scope
    # during the update to reduce stale-state modification risks.
    updated = case_query.filter_by(
        status=support_case.status
    ).update(
        {"status": requested_status},
        synchronize_session=False
    )

    if updated != 1:
        db.session.rollback()
        abort(409)

    record_audit(
        action="CASE_STATUS_UPDATED",
        actor_id=current_user.id,
        target_type="support_case",
        target_id=case_id,
        details=(
            f"Status changed from {support_case.status} "
            f"to {requested_status}."
        )
    )

    db.session.commit()

    flash("Support case status updated successfully.", "success")

    if current_user.role == "admin":
        return redirect(
            url_for("admin.view_case", case_id=case_id)
        )

    return redirect(
        url_for("cases.staff_view_case", case_id=case_id)
    )
