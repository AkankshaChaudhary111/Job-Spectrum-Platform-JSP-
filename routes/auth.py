# =============================================================
#  JSP – Job Spectrum Platform
#  routes/auth.py
#
#  Covers:
#   • Job-seeker registration  POST /register
#   • Employer registration    POST /employer/register
#   • Job-seeker login         GET|POST /login
#   • Employer login           GET|POST /employer/login
#   • Admin login              GET|POST /admin/login
#   • Universal logout         GET /logout
#   • Collar selection         GET|POST /select-collar
#
#  Blueprint name : "auth"
#  URL prefix     : ""   (routes use their full paths)
# =============================================================

from __future__ import annotations

import os
import uuid
from datetime import datetime

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
    current_app,
    session,
)
from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user,
)
from werkzeug.utils import secure_filename

from models import db
from models.user        import User, COLLAR_CHOICES
from models.employer    import Employer
from models.admin       import Admin
from models.notification import Notification
from models.activity_log import ActivityLog, ACTION_ADMIN_LOGIN, ACTION_ADMIN_LOGOUT

from utils.auth_helpers import (
    validate_seeker_registration,
    validate_employer_registration,
    validate_login_form,
    email_exists_seeker,
    email_exists_employer,
    phone_exists_seeker,
    is_valid_email,
    safe_next_url,
)

# ── Blueprint ─────────────────────────────────────────────────
auth = Blueprint("auth", __name__)


# =============================================================
# ALLOWED FILE EXTENSIONS
# =============================================================

ALLOWED_RESUME_EXTENSIONS     = {"pdf", "doc", "docx"}
ALLOWED_IMAGE_EXTENSIONS      = {"jpg", "jpeg", "png", "webp"}
ALLOWED_TRANSCRIPT_EXTENSIONS = {"pdf", "jpg", "jpeg", "png"}


def _allowed(filename: str, allowed: set) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in allowed
    )


def _save_upload(file_obj, subfolder: str, allowed: set) -> str | None:
    """
    Validate, rename to UUID, and save *file_obj* under
    ``static/uploads/<subfolder>/``.

    Returns the relative path string on success, None on failure.
    The relative path is suitable for storage in the DB and for
    use with url_for('static', filename=...).
    """
    if not file_obj or file_obj.filename == "":
        return None

    original = secure_filename(file_obj.filename)
    if not _allowed(original, allowed):
        return None

    ext        = original.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    rel_path   = os.path.join("uploads", subfolder, unique_name)
    abs_path   = os.path.join(current_app.static_folder, rel_path)

    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    file_obj.save(abs_path)

    # Return POSIX-style relative path for cross-platform DB storage
    return rel_path.replace("\\", "/")


def _delete_old_file(rel_path: str | None) -> None:
    """Remove a previously uploaded file from disk (best-effort)."""
    if not rel_path:
        return
    abs_path = os.path.join(current_app.static_folder, rel_path)
    try:
        if os.path.isfile(abs_path):
            os.remove(abs_path)
    except OSError:
        pass


# =============================================================
# ── JOB-SEEKER REGISTRATION ──────────────────────────────────
# =============================================================

@auth.route("/register", methods=["GET", "POST"])
def register():
    """
    GET  → render the multi-field seeker registration form.
    POST → validate, save to DB with hashed password, redirect to login.
    """
    # Already authenticated users should not reach registration
    if current_user.is_authenticated:
        return _redirect_authenticated()

    if request.method == "GET":
        return render_template("auth/register.html")

    # ── Collect form data ─────────────────────────────────────
    form = request.form

    # ── Server-side validation ────────────────────────────────
    errors = validate_seeker_registration(form)

    email = form.get("email", "").strip().lower()
    phone = form.get("phone", "").strip()

    if email_exists_seeker(email):
        errors.append("An account with this email already exists.")

    if email_exists_employer(email):
        errors.append(
            "This email is registered as an employer. "
            "Use a different email or log in at the employer portal."
        )

    if phone_exists_seeker(phone):
        errors.append("An account with this phone number already exists.")

    if errors:
        for err in errors:
            flash(err, "danger")
        return render_template("auth/register.html", form_data=form)

    # ── Handle file uploads ───────────────────────────────────
    photo_path      = _save_upload(
        request.files.get("photo"),
        "photos",
        ALLOWED_IMAGE_EXTENSIONS,
    )
    resume_path     = _save_upload(
        request.files.get("resume"),
        "resumes",
        ALLOWED_RESUME_EXTENSIONS,
    )
    transcript_path = _save_upload(
        request.files.get("transcript"),
        "transcripts",
        ALLOWED_TRANSCRIPT_EXTENSIONS,
    )

    # ── Parse optional numeric fields safely ──────────────────
    def _safe_float(val: str) -> float | None:
        try:
            return float(val) if val.strip() else None
        except (ValueError, AttributeError):
            return None

    def _safe_int(val: str) -> int:
        try:
            return int(val) if val.strip() else 0
        except (ValueError, AttributeError):
            return 0

    # ── Build User object ─────────────────────────────────────
    user = User(
        full_name          = form.get("full_name", "").strip(),
        fathers_name       = form.get("fathers_name", "").strip(),
        email              = email,
        phone              = phone,
        address            = form.get("address", "").strip() or None,
        city               = form.get("city", "").strip(),
        state              = form.get("state", "").strip(),
        date_of_birth      = _parse_date(form.get("date_of_birth", "")),
        qualification      = form.get("qualification", "").strip(),
        field_of_study     = form.get("field_of_study", "").strip(),
        marks_10th         = _safe_float(form.get("marks_10th", "")),
        marks_12th         = _safe_float(form.get("marks_12th", "")),
        skills             = form.get("skills", "").strip() or None,
        experience_years   = _safe_int(form.get("experience_years", "0")),
        current_employer   = form.get("current_employer", "").strip() or None,
        experience_detail  = form.get("experience_detail", "").strip() or None,
        photo              = photo_path,
        resume             = resume_path,
        college_cpi = _safe_float(form.get("college_cpi", "")),
        transcript         = transcript_path,
        collar_selected    = False,
    )
    user.set_password(form.get("password"))

    try:
        db.session.add(user)
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Seeker registration DB error: %s", exc)
        flash("Registration failed due to a server error. Please try again.", "danger")
        return render_template("auth/register.html", form_data=form)

    flash(
        "Registration successful! Please log in to continue.",
        "success",
    )
    return redirect(url_for("auth.login"))


# =============================================================
# ── EMPLOYER REGISTRATION ─────────────────────────────────────
# =============================================================

@auth.route("/employer/register", methods=["GET", "POST"])
def employer_register():
    """
    GET  → render employer registration form.
    POST → validate, persist, redirect to employer login.
    """
    if current_user.is_authenticated:
        return _redirect_authenticated()

    if request.method == "GET":
        return render_template("employer/register.html")

    form   = request.form
    errors = validate_employer_registration(form)

    email = form.get("email", "").strip().lower()

    if email_exists_employer(email):
        errors.append("An employer account with this email already exists.")

    if email_exists_seeker(email):
        errors.append(
            "This email is already registered as a job seeker. "
            "Use a different email."
        )

    if errors:
        for err in errors:
            flash(err, "danger")
        return render_template("employer/register.html", form_data=form)

    # ── Logo upload ───────────────────────────────────────────
    logo_path = _save_upload(
        request.files.get("company_logo"),
        "logos",
        ALLOWED_IMAGE_EXTENSIONS,
    )

    employer = Employer(
        company_name = form.get("company_name", "").strip(),
        email        = email,
        phone        = form.get("phone", "").strip(),
        address      = form.get("address", "").strip(),
        city         = form.get("city", "").strip(),
        state        = form.get("state", "").strip(),
        industry     = form.get("industry", "").strip(),
        website      = form.get("website", "").strip() or None,
        about        = form.get("about", "").strip() or None,
        company_logo = logo_path,
    )
    employer.set_password(form.get("password"))

    try:
        db.session.add(employer)
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        current_app.logger.error("Employer registration DB error: %s", exc)
        flash("Registration failed. Please try again.", "danger")
        return render_template("employer/register.html", form_data=form)

    flash(
        "Employer account created successfully! Please log in.",
        "success",
    )
    return redirect(url_for("auth.employer_login"))


# =============================================================
# ── JOB-SEEKER LOGIN ──────────────────────────────────────────
# =============================================================

@auth.route("/login", methods=["GET", "POST"])
def login():
    """
    GET  → show login form.
    POST → verify credentials; on success redirect to dashboard
           (or collar selection if collar not yet chosen).
    """
    if current_user.is_authenticated:
        return _redirect_authenticated()

    if request.method == "GET":
        return render_template(
            "auth/login.html",
            next=request.args.get("next", ""),
        )

    form   = request.form
    errors = validate_login_form(form)

    if errors:
        for err in errors:
            flash(err, "danger")
        return render_template("auth/login.html", form_data=form)

    email    = form.get("email", "").strip().lower()
    password = form.get("password", "")
    remember = bool(form.get("remember_me"))

    user: User | None = User.query.filter_by(email=email).first()

    if user is None or not user.check_password(password):
        flash("Invalid email or password.", "danger")
        return render_template("auth/login.html", form_data=form)

    if user.is_suspended:
        flash(
            "Your account has been suspended. "
            "Contact support for assistance.",
            "danger",
        )
        return render_template("auth/login.html", form_data=form)

    # ── Successful login ──────────────────────────────────────
    login_user(user, remember=remember)
    flash(f"Welcome back, {user.full_name.split()[0]}!", "success")

    # Direct to collar selection if not yet done
    if not user.collar_selected:
        return redirect(url_for("seeker.select_collar"))

    next_url = safe_next_url("seeker.dashboard")
    return redirect(next_url)


# =============================================================
# ── EMPLOYER LOGIN ────────────────────────────────────────────
# =============================================================

@auth.route("/employer/login", methods=["GET", "POST"])
def employer_login():
    """
    Separate login page for employer accounts.
    """
    if current_user.is_authenticated:
        return _redirect_authenticated()

    if request.method == "GET":
        return render_template(
            "employer/login.html",
            next=request.args.get("next", ""),
        )

    form   = request.form
    errors = validate_login_form(form)

    if errors:
        for err in errors:
            flash(err, "danger")
        return render_template("employer/login.html", form_data=form)

    email    = form.get("email", "").strip().lower()
    password = form.get("password", "")
    remember = bool(form.get("remember_me"))

    employer: Employer | None = Employer.query.filter_by(email=email).first()

    if employer is None or not employer.check_password(password):
        flash("Invalid email or password.", "danger")
        return render_template("employer/login.html", form_data=form)

    if employer.is_suspended:
        flash(
            "Your employer account has been suspended. "
            "Contact support@jobspectrum.in for assistance.",
            "danger",
        )
        return render_template("employer/login.html", form_data=form)

    login_user(employer, remember=remember)
    flash(f"Welcome back, {employer.company_name}!", "success")

    next_url = safe_next_url("employer.dashboard")
    return redirect(next_url)


# =============================================================
# ── ADMIN LOGIN ───────────────────────────────────────────────
# =============================================================

@auth.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """
    Admin login.  On success logs the action in activity_log.
    Admin panel uses a separate URL prefix (/admin/...).
    """
    if current_user.is_authenticated:
        return _redirect_authenticated()

    if request.method == "GET":
        return render_template("admin/login.html")

    form   = request.form
    errors = validate_login_form(form)

    if errors:
        for err in errors:
            flash(err, "danger")
        return render_template("admin/login.html")

    email    = form.get("email", "").strip().lower()
    password = form.get("password", "")

    admin: Admin | None = Admin.query.filter_by(email=email).first()

    if admin is None or not admin.check_password(password):
        flash("Invalid admin credentials.", "danger")
        current_app.logger.warning(
            "Failed admin login attempt for email=%s ip=%s",
            email,
            request.remote_addr,
        )
        return render_template("admin/login.html")

    if not admin.is_active:
        flash("This admin account has been deactivated.", "danger")
        return render_template("admin/login.html")

    login_user(admin, remember=False)   # never remember admin sessions

    # ── Audit log ─────────────────────────────────────────────
    try:
        entry = ActivityLog.log(
            admin_id   = admin.id,
            action     = ACTION_ADMIN_LOGIN,
            target_type= "admin",
            target_id  = admin.id,
            detail     = f"Admin '{admin.email}' logged in.",
            ip_address = request.remote_addr,
        )
        db.session.add(entry)
        db.session.commit()
    except Exception as exc:
        current_app.logger.error("Activity log write failed: %s", exc)
        db.session.rollback()

    flash("Admin login successful.", "success")
    return redirect(url_for("admin_bp.dashboard"))


# =============================================================
# ── LOGOUT ────────────────────────────────────────────────────
# =============================================================

@auth.route("/logout")
@login_required
def logout():
    """
    Universal logout – works for all three user types.
    Admin logout is also written to the activity_log.
    """
    from models.admin import Admin as AdminModel

    # Log admin logout before the session is cleared
    if isinstance(current_user, AdminModel):
        try:
            entry = ActivityLog.log(
                admin_id   = current_user.id,
                action     = ACTION_ADMIN_LOGOUT,
                target_type= "admin",
                target_id  = current_user.id,
                detail     = f"Admin '{current_user.email}' logged out.",
                ip_address = request.remote_addr,
            )
            db.session.add(entry)
            db.session.commit()
        except Exception as exc:
            current_app.logger.error("Logout log write failed: %s", exc)
            db.session.rollback()

    logout_user()
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("main.landing"))


# =============================================================
# ── COLLAR SELECTION ──────────────────────────────────────────
# NOTE: Collar selection is seeker-only; the decorator lives in
#       routes/seeker.py.  This auth route handles the redirect
#       for users who land on /select-collar before login.
# =============================================================

# (Collar selection route lives in routes/seeker.py – see Stage 4b)


# =============================================================
# INTERNAL HELPERS
# =============================================================

def _redirect_authenticated():
    """
    Send already-logged-in users to their appropriate dashboard
    instead of showing login / register pages again.
    """
    from models.user     import User     as UserModel
    from models.employer import Employer as EmployerModel
    from models.admin    import Admin    as AdminModel

    if isinstance(current_user, UserModel):
        if not current_user.collar_selected:
            return redirect(url_for("seeker.select_collar"))
        return redirect(url_for("seeker.dashboard"))

    if isinstance(current_user, EmployerModel):
        return redirect(url_for("employer.dashboard"))

    if isinstance(current_user, AdminModel):
        return redirect(url_for("admin_bp.dashboard"))

    # Fallback – should never reach here
    logout_user()
    return redirect(url_for("auth.login"))


def _parse_date(value: str):
    """
    Parse a date string from an HTML <input type="date"> (YYYY-MM-DD).
    Returns a datetime.date object or None.
    """
    if not value or not value.strip():
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None