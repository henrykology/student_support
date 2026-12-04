
from datetime import datetime, timezone

from flask import Blueprint, render_template, redirect, url_for, flash, abort, request
from flask_login import current_user

from app import db
from app.models import User, SupportCase, AuditLog
from app.security import role_required, validate_database_id
from app.audit import record_audit

admin = Blueprint("admin", __name__, url_prefix="/admin")


@admin.route("/users")
@role_required("admin")
def users():
    pending_students = User.query.filter_by(
        role="student",
        status="pending"
    ).order_by(User.created_at.asc()).all()

    return render_template(
        "admin/users.html",
        pending_students=pending_students
    )


@admin.route("/users/<int:user_id>/approve", methods=["POST"])
@role_required("admin")
def approve_user(user_id):
    validate_database_id(user_id)
    student = db.session.get(User, user_id)

    if student is None:
        abort(404)

    if student.role != "student" or student.status != "pending":
        abort(409)

    updated = User.query.filter_by(
        id=user_id,
        role="student",
        status="pending"
    ).update(
        {
            "status": "active",
            "approved_by": current_user.id,
            "approved_at": datetime.now(timezone.utc)
        },
        synchronize_session=False
    )

    if updated != 1:
        db.session.rollback()
        abort(409)

    record_audit(
        action="STUDENT_APPROVED",
        actor_id=current_user.id,
        target_type="user",
        target_id=student.id,
        details="Account status changed from pending to active."
    )

    db.session.commit()

    flash("Student account approved successfully.", "success")
    return redirect(url_for("admin.users"))


@admin.route("/cases", methods=["GET"])
@role_required("admin")
def list_cases():
    """Allow administrators to view all submitted support cases."""

    support_cases = SupportCase.query.order_by(
        SupportCase.created_at.desc(),
        SupportCase.id.desc()
    ).all()

    return render_template(
        "admin/cases.html",
        support_cases=support_cases
    )


@admin.route("/cases/<int:case_id>", methods=["GET"])
@role_required("admin")
def view_case(case_id):
    """Allow administrators to review individual support cases."""

    validate_database_id(case_id)
    support_case = db.session.get(SupportCase, case_id)

    if support_case is None:
        abort(404)

    eligible_staff = User.query.filter_by(
        role="staff",
        status="active"
    ).order_by(
        User.full_name.asc(),
        User.id.asc()
    ).all()

    return render_template(
        "admin/case_detail.html",
        support_case=support_case,
        eligible_staff=eligible_staff
    )


@admin.route("/cases/<int:case_id>/assign", methods=["POST"])
@role_required("admin")
def assign_case(case_id):
    """Allow administrators to assign cases to active staff."""

    validate_database_id(case_id)
    support_case = db.session.get(SupportCase, case_id)

    if support_case is None:
        abort(404)

    if support_case.status == "resolved":
        abort(409)

    staff_id = request.form.get("staff_id", type=int)

    validate_database_id(staff_id, error_code=400)

    staff = db.session.get(User, staff_id)

    if staff is None:
        abort(404)

    if staff.role != "staff" or staff.status != "active":
        abort(409)

    if support_case.assigned_to == staff.id:
        flash("Support case is already assigned to this staff member.", "info")
        return redirect(url_for("admin.view_case", case_id=case_id))

    previous_assignee = support_case.assigned_to

    eligible_staff_exists = User.query.filter_by(
        id=staff.id,
        role="staff",
        status="active"
    ).exists()
    # Recheck case state, previous assignment and staff eligibility
    # within the update to reduce concurrent modification risks.
    updated = SupportCase.query.filter(
        SupportCase.id == case_id,
        SupportCase.status != "resolved",
        SupportCase.assigned_to == previous_assignee,
        eligible_staff_exists
    ).update(
        {"assigned_to": staff.id},
        synchronize_session=False
    )

    if updated != 1:
        db.session.rollback()
        abort(409)

    audit_action = (
        "CASE_ASSIGNED"
        if previous_assignee is None
        else "CASE_REASSIGNED"
    )

    record_audit(
        action=audit_action,
        actor_id=current_user.id,
        target_type="support_case",
        target_id=support_case.id,
        details=(
            f"Previous staff ID: {previous_assignee}; "
            f"New staff ID: {staff.id}."
        )
    )

    db.session.commit()

    flash("Support case assigned successfully.", "success")

    return redirect(url_for("admin.view_case", case_id=case_id))


@admin.route("/cases/<int:case_id>/delete", methods=["POST"])
@role_required("admin")
def delete_case(case_id):
    """Allow administrators to delete confirmed, resolved cases."""

    validate_database_id(case_id)

    support_case = db.session.get(SupportCase, case_id)

    if support_case is None:
        abort(404)

    # Unresolved support requests must remain available.
    if support_case.status != "resolved":
        abort(409)

    # Require explicit confirmation independently of the interface.
    if request.form.get("confirm_delete") != "DELETE":
        abort(400)

    try:
        # Recheck the permitted state during the deletion operation.
        deleted = SupportCase.query.filter_by(
            id=case_id,
            status="resolved"
        ).delete(synchronize_session=False)

        if deleted != 1:
            abort(409)

        # Preserve accountability without copying confidential content.
        record_audit(
            action="CASE_DELETED",
            actor_id=current_user.id,
            target_type="support_case",
            target_id=case_id,
            details="Resolved support case deleted by administrator."
        )

        # Deletion and audit recording form one transaction.
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    flash("Support case deleted successfully.", "success")

    return redirect(url_for("admin.list_cases"))


@admin.route("/audit-logs", methods=["GET"])
@role_required("admin")
def audit_logs():
    """Allow administrators to review security audit events."""

    page = request.args.get("page", 1, type=int)

    if page < 1 or page > 100000:
        abort(400)

    pagination = AuditLog.query.order_by(
        AuditLog.created_at.desc(),
        AuditLog.id.desc()
    ).paginate(
        page=page,
        per_page=50,
        error_out=True
    )

    return render_template(
        "admin/audit_logs.html",
        audit_events=pagination.items,
        pagination=pagination
    )
