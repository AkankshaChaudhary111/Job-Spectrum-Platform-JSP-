# =============================================================
#  JSP – Job Spectrum Platform
#  routes/seeker.py  –  Stage 7  (complete)
# =============================================================

from __future__ import annotations
from flask import (Blueprint, flash, redirect, render_template,
                   request, url_for, current_app)
from flask_login import current_user, login_required
from sqlalchemy import or_
from models import db
from models.user         import User, COLLAR_CHOICES
from models.job          import Job
from models.application  import Application
from models.saved_job    import SavedJob
from models.notification import Notification
from utils.auth_helpers  import seeker_required

from utils.file_helpers import (
    save_uploaded_file,
    delete_old_file,
    ALLOWED_RESUME_EXTENSIONS,
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_DOCUMENT_EXTENSIONS,
)

seeker = Blueprint("seeker", __name__)
_VALID_COLLARS: set = set(COLLAR_CHOICES)

COLLAR_META = [
    {"value":"Blue Collar","icon":"bi-tools","accent":"#1a56db",
     "bg_light":"#dbeafe","text_color":"#1e40af","badge_label":"Blue Collar",
     "headline":"Skilled Trades & Technical Work",
     "description":"Hands-on, skilled, and technical roles in manufacturing, construction, electrical, mechanical, and vocational trades.",
     "roles":["Electrician","Welder & Fabricator","CNC Machine Operator","Plumber","Auto Mechanic","Construction Worker","ITI Technician","Factory / Production Worker"],
     "suitable_for":"ITI / Diploma holders, vocational trainees, skilled tradespeople"},
    {"value":"White Collar","icon":"bi-briefcase-fill","accent":"#6b7280",
     "bg_light":"#f3f4f6","text_color":"#374151","badge_label":"White Collar",
     "headline":"Corporate, Professional & Knowledge Work",
     "description":"Office-based professional roles in IT, finance, management, HR, marketing, and banking.",
     "roles":["Software Developer","Data Analyst","HR Manager","Accountant / CA","Marketing Executive","Business Analyst","Bank Clerk / PO","Project Manager"],
     "suitable_for":"Graduates, post-graduates, MBA / B.Tech professionals"},
    {"value":"Grey Collar","icon":"bi-heart-pulse-fill","accent":"#9ca3af",
     "bg_light":"#e5e7eb","text_color":"#4b5563","badge_label":"Grey Collar",
     "headline":"Service, Healthcare & Public Sector",
     "description":"Roles bridging blue and white collar worlds — healthcare, education, government services, social work, and security.",
     "roles":["Staff Nurse / ANM","School Teacher","Government Clerk","Security Guard","Lab Technician","Paramedic / EMT","Social Worker","Police / Defence"],
     "suitable_for":"10+2 / graduates in health, education, or govt. service tracks"},
    {"value":"Black Collar","icon":"bi-hammer","accent":"#374151",
     "bg_light":"#e5e7eb","text_color":"#111827","badge_label":"Black Collar",
     "headline":"Heavy Industry, Mining & High-Risk Operations",
     "description":"Specialised high-risk roles in coal mining, oil & gas, power plants, and heavy industrial machinery operations.",
     "roles":["Mine Operator / Driller","Oil Rig Worker","Power Plant Technician","Blast Crew Member","Heavy Equipment Operator","Pipeline Technician"],
     "suitable_for":"Experienced workers with safety certifications"},
]
_COLLAR_STYLE = {m["value"]: m for m in COLLAR_META}

# ── Collar selection ──────────────────────────────────────────
@seeker.route("/select-collar", methods=["GET","POST"])
@login_required
@seeker_required
def select_collar():
    if request.method == "GET":
        return render_template("seeker/collar_select.html",
                               collar_meta=COLLAR_META,
                               current_collar=current_user.collar)
    chosen = request.form.get("collar","").strip()
    if not chosen:
        flash("Please select a collar category.","warning")
        return render_template("seeker/collar_select.html",
                               collar_meta=COLLAR_META,
                               current_collar=current_user.collar)
    if chosen not in _VALID_COLLARS:
        flash("Invalid selection.","danger")
        return render_template("seeker/collar_select.html",
                               collar_meta=COLLAR_META,
                               current_collar=current_user.collar)
    try:
        current_user.collar = chosen
        current_user.collar_selected = True
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Collar save error: %s", exc)
        flash("Could not save selection. Try again.","danger")
        return render_template("seeker/collar_select.html",
                               collar_meta=COLLAR_META,
                               current_collar=current_user.collar)
    flash(f"Set up as <strong>{chosen}</strong> professional!","success")
    return redirect(url_for("seeker.dashboard"))

# ── Dashboard ─────────────────────────────────────────────────
@seeker.route("/dashboard")
@login_required
@seeker_required
def dashboard():
    q        = request.args.get("q","").strip()
    location = request.args.get("location","").strip()
    job_type = request.args.get("job_type","").strip()

    jq = Job.query.filter(
        Job.collar    == current_user.collar,
        Job.is_active  == True,
        Job.is_flagged == False,
    )
    if q:
        like = f"%{q}%"
        jq = jq.filter(or_(Job.title.ilike(like),
                           Job.company_name.ilike(like),
                           Job.skills_required.ilike(like)))
    if location:
        jq = jq.filter(Job.location.ilike(f"%{location}%"))
    if job_type:
        jq = jq.filter(Job.job_type == job_type)

    jobs = jq.order_by(Job.posted_at.desc()).limit(20).all()

    applied_ids = {r.job_id for r in
                   Application.query.filter_by(user_id=current_user.id)
                   .with_entities(Application.job_id).all()}
    saved_ids   = {r.job_id for r in
                   SavedJob.query.filter_by(user_id=current_user.id)
                   .with_entities(SavedJob.job_id).all()}

    stats = {
        "total_collar_jobs": Job.query.filter(
            Job.collar==current_user.collar,
            Job.is_active==True, Job.is_flagged==False).count(),
        "total_applied": Application.query.filter_by(
            user_id=current_user.id).count(),
        "total_saved":   SavedJob.query.filter_by(
            user_id=current_user.id).count(),
        "unread_notifs": Notification.query.filter_by(
            user_id=current_user.id, is_read=False).count(),
    }
    collar_style = _COLLAR_STYLE.get(current_user.collar or "", {})
    return render_template("seeker/dashboard.html",
                           jobs=jobs, stats=stats,
                           applied_ids=applied_ids, saved_ids=saved_ids,
                           collar_style=collar_style,
                           q=q, location=location, job_type=job_type)

# ── Profile ───────────────────────────────────────────────────
@seeker.route("/profile", methods=["GET", "POST"])
@login_required
@seeker_required
def profile():
    if request.method == "GET":
        return render_template(
            "seeker/profile.html",
            collar_choices=COLLAR_CHOICES,
            collar_style=_COLLAR_STYLE.get(current_user.collar or "", ""),
        )

    f = request.form
    s = lambda k, d="": f.get(k, d).strip()

    def _fl(k):
        try:
            v = f.get(k, "").strip()
            return float(v) if v else None
        except Exception:
            return None

    def _it(k, d=0):
        try:
            return int(f.get(k, d))
        except Exception:
            return d

    def save_file_if_present(field_name, folder, prefix, allowed_extensions, user_attr):
        file_obj = request.files.get(field_name)

        if not file_obj or file_obj.filename == "":
            return

        old_path = getattr(current_user, user_attr, None)

        new_path = save_uploaded_file(
            file_obj=file_obj,
            upload_folder=folder,
            prefix=f"{prefix}_user_{current_user.id}",
            allowed_extensions=allowed_extensions,
        )

        setattr(current_user, user_attr, new_path)

        if old_path:
            delete_old_file(old_path)

    errors = []

    if not s("full_name"):
        errors.append("Full name is required.")

    if not s("phone"):
        errors.append("Phone number is required.")

    nc = s("collar")

    if nc and nc not in _VALID_COLLARS:
        errors.append("Invalid collar.")
        nc = current_user.collar

    if errors:
        for e in errors:
            flash(e, "danger")

        return render_template(
            "seeker/profile.html",
            collar_choices=COLLAR_CHOICES,
            collar_style=_COLLAR_STYLE.get(current_user.collar or "", ""),
        )

    try:
        current_user.full_name = s("full_name")
        current_user.fathers_name = s("fathers_name")
        current_user.phone = s("phone")
        current_user.address = s("address") or None
        current_user.city = s("city")
        current_user.state = s("state")
        current_user.qualification = s("qualification")
        current_user.field_of_study = s("field_of_study")
        current_user.skills = s("skills") or None
        current_user.experience_years = _it("experience_years")
        current_user.current_employer = s("current_employer") or None
        current_user.experience_detail = s("experience_detail") or None
        current_user.marks_10th = _fl("marks_10th")
        current_user.marks_12th = _fl("marks_12th")

        if nc:
            current_user.collar = nc
            current_user.collar_selected = True

        # Stage 10 file uploads
        save_file_if_present(
            "resume",
            "resumes",
            "resume",
            ALLOWED_RESUME_EXTENSIONS,
            "resume",
        )

        save_file_if_present(
            "photo",
            "photos",
            "photo",
            ALLOWED_IMAGE_EXTENSIONS,
            "photo",
        )

        save_file_if_present(
            "transcript",
            "transcripts",
            "transcript",
            ALLOWED_DOCUMENT_EXTENSIONS,
            "transcript",
        )

        # These two will work only if columns exist in User model/database.
        if hasattr(current_user, "tenth_marksheet_path"):
            save_file_if_present(
                "tenth_marksheet",
                "transcripts",
                "tenth_marksheet",
                ALLOWED_DOCUMENT_EXTENSIONS,
                "tenth_marksheet_path",
            )

        if hasattr(current_user, "twelfth_marksheet_path"):
            save_file_if_present(
                "twelfth_marksheet",
                "transcripts",
                "twelfth_marksheet",
                ALLOWED_DOCUMENT_EXTENSIONS,
                "twelfth_marksheet_path",
            )

        db.session.commit()
        flash("Profile updated successfully!", "success")

    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "danger")

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Profile update error: %s", exc)
        flash("Could not save profile. Try again.", "danger")

    return redirect(url_for("seeker.profile"))

# ── Applied jobs ──────────────────────────────────────────────
@seeker.route("/applied-jobs")
@login_required
@seeker_required
def applied_jobs():
    applications = (Application.query
                    .filter_by(user_id=current_user.id)
                    .order_by(Application.applied_at.desc()).all())
    return render_template("seeker/applied_jobs.html",
                           applications=applications)

# ── Saved jobs ────────────────────────────────────────────────
@seeker.route("/saved-jobs")
@login_required
@seeker_required
def saved_jobs():
    saved = (SavedJob.query
             .filter_by(user_id=current_user.id)
             .order_by(SavedJob.saved_at.desc()).all())
    applied_ids = {r.job_id for r in
                   Application.query.filter_by(user_id=current_user.id)
                   .with_entities(Application.job_id).all()}
    return render_template("seeker/saved_jobs.html",
                           saved=saved, applied_ids=applied_ids)

# ── Save job ──────────────────────────────────────────────────
@seeker.route("/save-job/<int:job_id>", methods=["POST"])
@login_required
@seeker_required
def save_job(job_id):
    job = Job.query.get_or_404(job_id)
    if SavedJob.query.filter_by(user_id=current_user.id,job_id=job_id).first():
        flash(f"'{job.title}' is already saved.","info")
    else:
        try:
            db.session.add(SavedJob(user_id=current_user.id,job_id=job_id))
            db.session.commit()
            flash(f"'{job.title}' saved!","success")
        except Exception as exc:
            db.session.rollback()
            current_app.logger.error("Save job error: %s",exc)
            flash("Could not save. Try again.","danger")
    return redirect(request.referrer or url_for("seeker.dashboard"))

# ── Unsave job ────────────────────────────────────────────────
@seeker.route("/unsave-job/<int:job_id>", methods=["POST"])
@login_required
@seeker_required
def unsave_job(job_id):
    sv = SavedJob.query.filter_by(user_id=current_user.id,job_id=job_id).first()
    if sv:
        try:
            db.session.delete(sv); db.session.commit()
            flash("Removed from saved jobs.","info")
        except Exception as exc:
            db.session.rollback()
            current_app.logger.error("Unsave error: %s",exc)
            flash("Could not remove. Try again.","danger")
    return redirect(request.referrer or url_for("seeker.saved_jobs"))

# ── Apply job ────────────────────────────────────────────────
@seeker.route("/apply/<int:job_id>", methods=["POST"])
@login_required
@seeker_required
def apply_job(job_id):

    job = Job.query.get_or_404(job_id)

    if not job.is_active:
        flash("This job is no longer active.", "warning")
        return redirect(request.referrer or url_for("seeker.dashboard"))

    if job.is_flagged:
        flash("This job is currently unavailable.", "danger")
        return redirect(request.referrer or url_for("seeker.dashboard"))

    if job.collar != current_user.collar:
        flash("You can only apply to jobs matching your collar.", "danger")
        return redirect(request.referrer or url_for("seeker.dashboard"))

    existing = Application.query.filter_by(
        user_id=current_user.id,
        job_id=job.id,
    ).first()

    if existing:
        flash("You have already applied for this job.", "info")
        return redirect(request.referrer or url_for("seeker.dashboard"))

    try:
        application = Application(
            user_id=current_user.id,
            job_id=job.id,
            employer_id=job.employer_id,
            status="pending",
        )

        db.session.add(application)
        db.session.commit()

        flash("Application submitted successfully!", "success")

    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Application error: %s", exc)
        flash("Could not apply for this job.", "danger")

    return redirect(request.referrer or url_for("seeker.applied_jobs"))

# ── Notifications ─────────────────────────────────────────────
@seeker.route("/notifications")
@login_required
@seeker_required
def notifications():
    notifs = (Notification.query.filter_by(user_id=current_user.id)
              .order_by(Notification.created_at.desc()).all())
    try:
        Notification.query.filter_by(user_id=current_user.id,is_read=False)\
                    .update({"is_read":True})
        db.session.commit()
    except Exception:
        db.session.rollback()
    return render_template("seeker/notifications.html", notifs=notifs)

# ── Coming-soon placeholders ──────────────────────────────────
def _coming(feature, icon, desc):
    return render_template("seeker/coming_soon.html",
                           feature=feature, icon=icon, description=desc)

@seeker.route("/mentor")
@login_required
@seeker_required
def mentor():
    return _coming("Mentor Connect","bi-people-fill",
                   "Get guidance from industry professionals matched to your collar type.")

@seeker.route("/courses")
@login_required
@seeker_required
def courses():
    return _coming("Skill Courses","bi-play-circle-fill",
                   "Curated courses to upskill and advance your career.")

@seeker.route("/competitions")
@login_required
@seeker_required
def competitions():
    return _coming("Competitions","bi-trophy-fill",
                   "Participate in job-specific competitions and win recognition.")

@seeker.route("/mock-test")
@login_required
@seeker_required
def mock_test():
    return _coming("Mock Tests","bi-clipboard2-check-fill",
                   "Practice aptitude, technical, and domain-specific tests.")

@seeker.route("/mock-interview")
@login_required
@seeker_required
def mock_interview():
    return _coming("Mock Interviews","bi-camera-video-fill",
                   "AI-assisted mock interviews to build confidence.")

@seeker.route("/help")
@login_required
@seeker_required
def help_page():
    return _coming("Help & Support","bi-headset",
                   "Contact support or browse the FAQ.")