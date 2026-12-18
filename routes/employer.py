# =============================================================
#  JSP – Job Spectrum Platform
#  routes/employer.py  –  Stage 8
# =============================================================

from __future__ import annotations
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for, current_app
from flask_login import current_user, login_required

from models import db
from models.job import Job, COLLAR_CHOICES, JOB_TYPE_CHOICES
from models.application import Application, APPLICATION_STATUSES
from models.notification import Notification
from utils.auth_helpers import employer_required

employer = Blueprint("employer", __name__, url_prefix="/employer")


def _stats():
    total_jobs = Job.query.filter_by(employer_id=current_user.id).count()
    active_jobs = Job.query.filter_by(employer_id=current_user.id, is_active=True).count()
    total_apps = Application.query.filter_by(employer_id=current_user.id).count()
    shortlisted = Application.query.filter_by(employer_id=current_user.id, status="Shortlisted").count()

    return {
        "total_jobs": total_jobs,
        "active_jobs": active_jobs,
        "total_apps": total_apps,
        "shortlisted": shortlisted,
    }


@employer.route("/dashboard")
@login_required
@employer_required
def dashboard():
    jobs = (
        Job.query
        .filter_by(employer_id=current_user.id)
        .order_by(Job.posted_at.desc())
        .all()
    )

    app_counts = {}
    for job in jobs:
        app_counts[job.id] = Application.query.filter_by(job_id=job.id).count()

    return render_template(
        "employer/dashboard.html",
        jobs=jobs,
        app_counts=app_counts,
        stats=_stats(),
    )


@employer.route("/post-job", methods=["GET", "POST"])
@login_required
@employer_required
def post_job():
    if request.method == "GET":
        return render_template(
            "employer/post_job.html",
            collar_choices=COLLAR_CHOICES,
            job_type_choices=JOB_TYPE_CHOICES,
            job=None,
        )

    form = request.form

    def s(key, default=""):
        return form.get(key, default).strip()

    errors = []

    if not s("title"):
        errors.append("Job title is required.")
    if not s("location"):
        errors.append("Location is required.")
    if not s("collar"):
        errors.append("Collar type is required.")
    if not s("description"):
        errors.append("Job description is required.")
    if s("collar") and s("collar") not in COLLAR_CHOICES:
        errors.append("Invalid collar type.")

    if errors:
        for error in errors:
            flash(error, "danger")

        return render_template(
            "employer/post_job.html",
            collar_choices=COLLAR_CHOICES,
            job_type_choices=JOB_TYPE_CHOICES,
            job=None,
            form_data=form,
        )

    expires = None
    raw_exp = s("expires_at")

    if raw_exp:
        try:
            expires = datetime.strptime(raw_exp, "%Y-%m-%d").date()
        except ValueError:
            expires = None

    try:
        job = Job(
            employer_id=current_user.id,
            company_name=s("company_name") or current_user.company_name,
            title=s("title"),
            location=s("location"),
            city=s("city"),
            state=s("state"),
            salary_range=s("salary_range") or None,
            job_type=s("job_type") or "Full Time",
            collar=s("collar"),
            description=s("description"),
            skills_required=s("skills_required") or None,
            vacancies=int(s("vacancies") or 1),
            experience_required=s("experience_required") or "Fresher",
            is_active=True,
            expires_at=expires,
        )

        db.session.add(job)
        db.session.commit()

        flash("Job posted successfully!", "success")
        return redirect(url_for("employer.dashboard"))

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Post job error: %s", exc)
        flash("Could not post job. Please try again.", "danger")

        return render_template(
            "employer/post_job.html",
            collar_choices=COLLAR_CHOICES,
            job_type_choices=JOB_TYPE_CHOICES,
            job=None,
            form_data=form,
        )


@employer.route("/edit-job/<int:job_id>", methods=["GET", "POST"])
@login_required
@employer_required
def edit_job(job_id):
    job = Job.query.filter_by(
        id=job_id,
        employer_id=current_user.id,
    ).first_or_404()

    if request.method == "GET":
        return render_template(
            "employer/post_job.html",
            collar_choices=COLLAR_CHOICES,
            job_type_choices=JOB_TYPE_CHOICES,
            job=job,
        )

    form = request.form

    def s(key, default=""):
        return form.get(key, default).strip()

    errors = []

    if not s("title"):
        errors.append("Job title is required.")
    if not s("location"):
        errors.append("Location is required.")
    if not s("collar"):
        errors.append("Collar type is required.")
    if not s("description"):
        errors.append("Job description is required.")

    if errors:
        for error in errors:
            flash(error, "danger")

        return render_template(
            "employer/post_job.html",
            collar_choices=COLLAR_CHOICES,
            job_type_choices=JOB_TYPE_CHOICES,
            job=job,
        )

    expires = job.expires_at
    raw_exp = s("expires_at")

    if raw_exp:
        try:
            expires = datetime.strptime(raw_exp, "%Y-%m-%d").date()
        except ValueError:
            pass

    try:
        job.title = s("title")
        job.company_name = s("company_name") or current_user.company_name
        job.location = s("location")
        job.city = s("city")
        job.state = s("state")
        job.salary_range = s("salary_range") or None
        job.job_type = s("job_type") or "Full Time"
        job.collar = s("collar")
        job.description = s("description")
        job.skills_required = s("skills_required") or None
        job.vacancies = int(s("vacancies") or 1)
        job.experience_required = s("experience_required") or "Fresher"
        job.is_active = form.get("is_active") == "1"
        job.expires_at = expires

        db.session.commit()
        flash("Job updated successfully!", "success")

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Edit job error: %s", exc)
        flash("Could not update job. Please try again.", "danger")

    return redirect(url_for("employer.dashboard"))


@employer.route("/delete-job/<int:job_id>", methods=["POST"])
@login_required
@employer_required
def delete_job(job_id):
    job = Job.query.filter_by(
        id=job_id,
        employer_id=current_user.id,
    ).first_or_404()

    action = request.form.get("action", "deactivate")

    try:
        if action == "delete":
            title = job.title
            db.session.delete(job)
            db.session.commit()
            flash(f"Job '{title}' deleted permanently.", "info")
        else:
            job.is_active = False
            db.session.commit()
            flash(f"Job '{job.title}' deactivated.", "info")

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Delete job error: %s", exc)
        flash("Operation failed. Please try again.", "danger")

    return redirect(url_for("employer.dashboard"))


@employer.route("/applicants/<int:job_id>")
@login_required
@employer_required
def applicants(job_id):
    job = Job.query.filter_by(
        id=job_id,
        employer_id=current_user.id,
    ).first_or_404()

    applications = (
        Application.query
        .filter_by(job_id=job_id)
        .order_by(Application.applied_at.desc())
        .all()
    )

    return render_template(
        "employer/applicants.html",
        job=job,
        applications=applications,
        statuses=APPLICATION_STATUSES,
    )


@employer.route("/candidate/<int:application_id>")
@login_required
@employer_required
def candidate(application_id):
    app = Application.query.filter_by(
        id=application_id,
        employer_id=current_user.id,
    ).first_or_404()

    return render_template(
        "employer/candidate.html",
        app=app,
        candidate=app.user,
        statuses=APPLICATION_STATUSES,
    )


@employer.route("/update-status/<int:application_id>", methods=["POST"])
@login_required
@employer_required
def update_status(application_id):
    app = Application.query.filter_by(
        id=application_id,
        employer_id=current_user.id,
    ).first_or_404()

    new_status = request.form.get("status", "").strip()

    if new_status not in APPLICATION_STATUSES:
        flash("Invalid status value.", "danger")
        return redirect(request.referrer or url_for("employer.dashboard"))

    old_status = app.status

    try:
        app.update_status(new_status)
        db.session.commit()

        msg = (
            f"Your application for '{app.job.title}' at "
            f"{current_user.company_name} has been updated to "
            f"<strong>{new_status}</strong>."
        )

        notification = Notification.create(
            user_id=app.user_id,
            message=msg,
            link="/applied-jobs",
        )

        db.session.add(notification)
        db.session.commit()

        flash(f"Status updated from {old_status} to {new_status}.", "success")

    except ValueError as error:
        flash(str(error), "danger")

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Status update error: %s", exc)
        flash("Could not update status. Try again.", "danger")

    return redirect(
        request.referrer or url_for("employer.applicants", job_id=app.job_id)
    )

# ── Update application status ────────────────────────────────
@employer.route("/update-application-status/<int:application_id>", methods=["POST"])
@login_required
@employer_required
def update_application_status(application_id):

    application = Application.query.get_or_404(application_id)

    # Security: employer can update only their own job applications
    if application.job.employer_id != current_user.id:
        flash("You are not allowed to update this application.", "danger")
        return redirect(url_for("employer.dashboard"))

    new_status = request.form.get("status", "").strip().lower()

    allowed_statuses = {"pending", "reviewed", "shortlisted", "rejected"}

    if new_status not in allowed_statuses:
        flash("Invalid application status.", "danger")
        return redirect(
            request.referrer or url_for("employer.candidate", application_id=application.id)
        )

    try:
        application.status = new_status
        db.session.commit()

        # Optional notification
        try:
            notif = Notification.create(
                user_id=application.user_id,
                message=f"Your application for {application.job.title} has been {new_status}.",
                link=url_for("seeker.applied_jobs"),
            )
            db.session.add(notif)
            db.session.commit()
        except Exception:
            db.session.rollback()

        flash("Application status updated successfully.", "success")

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Status update error: %s", exc)
        flash("Could not update application status.", "danger")

    return redirect(url_for("employer.candidate", application_id=application.id))
