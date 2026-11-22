
from datetime import datetime, timezone

from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_login import current_user

from app import db
from app.models import User
from app.security import role_required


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
    student = db.session.get(User, user_id)

    if student is None:
        abort(404)

    if student.role != "student" or student.status != "pending":
        abort(409)

    student.status = "active"
    student.approved_by = current_user.id
    student.approved_at = datetime.now(timezone.utc)

    db.session.commit()

    flash("Student account approved successfully.", "success")
    return redirect(url_for("admin.users"))
