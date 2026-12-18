# =============================================================
#  JSP – Job Spectrum Platform
#  utils/auth_helpers.py
#
#  Contains:
#   • Flask-Login user_loader  (dispatches on prefixed ID)
#   • Role-based access decorators  (seeker / employer / admin)
#   • Input validation helpers  (registration, login)
#   • General security utilities
#
#  Import this module inside app.py AFTER initialising
#  Flask-Login so the user_loader callback is registered.
# =============================================================

from __future__ import annotations

import re
from functools import wraps
from typing import Callable, Optional

from flask import flash, redirect, url_for, request, abort
from flask_login import LoginManager, current_user

# ── LoginManager singleton ────────────────────────────────────
# Initialised here; app.py calls  login_manager.init_app(app)
login_manager = LoginManager()
login_manager.session_protection = "strong"

# Where Flask-Login redirects unauthenticated requests
# (overridden per role by the decorators below)
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "warning"


# =============================================================
# USER LOADER
# =============================================================
# IDs are prefixed in each model's get_id():
#   User     →  "user-{id}"
#   Employer →  "employer-{id}"
#   Admin    →  "admin-{id}"
#
# This single callback handles all three types so only one
# LoginManager instance is needed.
# =============================================================

@login_manager.user_loader
def load_user(user_id: str):
    """
    Called by Flask-Login on every request to restore the
    current user from the session cookie.

    Returns None (not an exception) when the ID is not found –
    Flask-Login treats None as "not logged in".
    """
    # Import here to avoid circular imports at module load time
    from models.user        import User
    from models.employer    import Employer
    from models.admin       import Admin

    if user_id.startswith("user-"):
        pk = _safe_int(user_id[len("user-"):])
        return User.query.get(pk) if pk else None

    if user_id.startswith("employer-"):
        pk = _safe_int(user_id[len("employer-"):])
        return Employer.query.get(pk) if pk else None

    if user_id.startswith("admin-"):
        pk = _safe_int(user_id[len("admin-"):])
        return Admin.query.get(pk) if pk else None

    # Unknown prefix – treat as unauthenticated
    return None


def _safe_int(value: str) -> Optional[int]:
    """Return int(value) or None if conversion fails."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


# =============================================================
# ROLE DETECTION HELPERS
# =============================================================

def is_seeker() -> bool:
    """True when the logged-in user is a job seeker."""
    from models.user import User
    return current_user.is_authenticated and isinstance(current_user, User)


def is_employer() -> bool:
    """True when the logged-in user is an employer."""
    from models.employer import Employer
    return current_user.is_authenticated and isinstance(current_user, Employer)


def is_admin() -> bool:
    """True when the logged-in user is an admin."""
    from models.admin import Admin
    return current_user.is_authenticated and isinstance(current_user, Admin)


# =============================================================
# ROLE-BASED ACCESS DECORATORS
# =============================================================

def seeker_required(f: Callable) -> Callable:
    """
    Decorator: allow access only to authenticated job seekers.

    Redirect rules
    ──────────────
    • Not logged in at all          → /login  (with warning flash)
    • Logged in as employer         → /employer/dashboard
    • Logged in as admin            → /admin/dashboard
    • Logged in as suspended seeker → /login  (account suspended)
    • Logged in, collar not chosen  → /select-collar
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        from models.user import User

        if not current_user.is_authenticated:
            flash("Please log in to access your dashboard.", "warning")
            return redirect(url_for("auth.login", next=request.path))

        if not isinstance(current_user, User):
            flash("Access restricted to job seeker accounts.", "danger")
            if is_employer():
                return redirect(url_for("employer.dashboard"))
            if is_admin():
                return redirect(url_for("admin_bp.dashboard"))
            return redirect(url_for("auth.login"))

        if current_user.is_suspended:
            flash(
                "Your account has been suspended. "
                "Contact support for assistance.",
                "danger",
            )
            return redirect(url_for("auth.login"))

        # Force collar selection before any dashboard page
        collar_exempt = {
            "auth.logout",
            "seeker.select_collar",
            "seeker.save_collar",
        }
        if (
            not current_user.collar_selected
            and request.endpoint not in collar_exempt
        ):
            return redirect(url_for("seeker.select_collar"))

        return f(*args, **kwargs)

    return decorated


def employer_required(f: Callable) -> Callable:
    """
    Decorator: allow access only to authenticated, non-suspended
    employer accounts.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        from models.employer import Employer

        if not current_user.is_authenticated:
            flash("Please log in to your employer account.", "warning")
            return redirect(url_for("auth.employer_login", next=request.path))

        if not isinstance(current_user, Employer):
            flash("Access restricted to employer accounts.", "danger")
            if is_seeker():
                return redirect(url_for("seeker.dashboard"))
            if is_admin():
                return redirect(url_for("admin_bp.dashboard"))
            return redirect(url_for("auth.employer_login"))

        if current_user.is_suspended:
            flash(
                "Your employer account has been suspended. "
                "Contact support@jobspectrum.in for assistance.",
                "danger",
            )
            return redirect(url_for("auth.employer_login"))

        return f(*args, **kwargs)

    return decorated


def admin_required(f: Callable) -> Callable:
    """
    Decorator: allow access only to authenticated, active admins.
    Returns HTTP 403 rather than a redirect to prevent admin URL
    enumeration by non-admin users.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        from models.admin import Admin

        if not current_user.is_authenticated:
            flash("Admin login required.", "warning")
            return redirect(url_for("auth.admin_login"))

        if not isinstance(current_user, Admin):
            # Do not reveal that an admin panel exists to normal users
            abort(403)

        if not current_user.is_active:
            flash("This admin account has been deactivated.", "danger")
            return redirect(url_for("auth.admin_login"))

        return f(*args, **kwargs)

    return decorated


# =============================================================
# INPUT VALIDATION HELPERS
# =============================================================

# ── Email ─────────────────────────────────────────────────────

_EMAIL_RE = re.compile(
    r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)

def is_valid_email(email: str) -> bool:
    """Return True if *email* matches a basic RFC-5322 pattern."""
    return bool(_EMAIL_RE.match(email.strip()))


# ── Phone ─────────────────────────────────────────────────────

_PHONE_RE = re.compile(r"^\+?[0-9\s\-]{7,20}$")

def is_valid_phone(phone: str) -> bool:
    """Return True for phone numbers 7–20 digits (allows +, spaces, dashes)."""
    return bool(_PHONE_RE.match(phone.strip()))


# ── Password ──────────────────────────────────────────────────

def is_strong_password(password: str) -> tuple[bool, str]:
    """
    Validate password strength.

    Rules:
      • At least 8 characters
      • At least one uppercase letter
      • At least one lowercase letter
      • At least one digit
      • At least one special character  (!@#$%^&*()_+-=[]{}|;':\",./<>?)

    Returns (True, "") on success, (False, reason_string) on failure.
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    if not re.search(r"[!@#$%^&*()\-_=+\[\]{}|;:'\",.<>?/\\`~]", password):
        return False, "Password must contain at least one special character."
    return True, ""


# ── Registration form validation ──────────────────────────────

def validate_seeker_registration(form: dict) -> list[str]:
    """
    Validate all fields submitted from the seeker registration form.

    *form* is the raw request.form MultiDict (or any dict-like).
    Returns a list of error strings; empty list means valid.
    """
    errors: list[str] = []

    full_name = form.get("full_name", "").strip()
    email     = form.get("email", "").strip()
    phone     = form.get("phone", "").strip()
    password  = form.get("password", "")
    confirm   = form.get("confirm_password", "")

    if not full_name:
        errors.append("Full name is required.")
    elif len(full_name) < 2:
        errors.append("Full name must be at least 2 characters.")

    if not email:
        errors.append("Email address is required.")
    elif not is_valid_email(email):
        errors.append("Enter a valid email address.")

    if not phone:
        errors.append("Phone number is required.")
    elif not is_valid_phone(phone):
        errors.append("Enter a valid phone number.")

    if not password:
        errors.append("Password is required.")
    else:
        ok, reason = is_strong_password(password)
        if not ok:
            errors.append(reason)

    if password != confirm:
        errors.append("Passwords do not match.")

    return errors


def validate_employer_registration(form: dict) -> list[str]:
    """
    Validate fields submitted from the employer registration form.
    Returns a list of error strings; empty list means valid.
    """
    errors: list[str] = []

    company_name = form.get("company_name", "").strip()
    email        = form.get("email", "").strip()
    phone        = form.get("phone", "").strip()
    password     = form.get("password", "")
    confirm      = form.get("confirm_password", "")
    address      = form.get("address", "").strip()

    if not company_name:
        errors.append("Company name is required.")
    elif len(company_name) < 2:
        errors.append("Company name must be at least 2 characters.")

    if not email:
        errors.append("Email address is required.")
    elif not is_valid_email(email):
        errors.append("Enter a valid email address.")

    if not phone:
        errors.append("Phone number is required.")
    elif not is_valid_phone(phone):
        errors.append("Enter a valid phone number.")

    if not address:
        errors.append("Company address is required.")

    if not password:
        errors.append("Password is required.")
    else:
        ok, reason = is_strong_password(password)
        if not ok:
            errors.append(reason)

    if password != confirm:
        errors.append("Passwords do not match.")

    return errors


# ── Login form validation ─────────────────────────────────────

def validate_login_form(form: dict) -> list[str]:
    """
    Minimal validation for any login form (email + password).
    Returns a list of error strings; empty list means valid.
    """
    errors: list[str] = []

    email    = form.get("email", "").strip()
    password = form.get("password", "")

    if not email:
        errors.append("Email address is required.")
    elif not is_valid_email(email):
        errors.append("Enter a valid email address.")

    if not password:
        errors.append("Password is required.")

    return errors


# =============================================================
# DUPLICATE-CHECK HELPERS
# =============================================================

def email_exists_seeker(email: str) -> bool:
    """True if *email* is already registered as a job seeker."""
    from models.user import User
    return User.query.filter_by(email=email.strip().lower()).first() is not None


def email_exists_employer(email: str) -> bool:
    """True if *email* is already registered as an employer."""
    from models.employer import Employer
    return (
        Employer.query.filter_by(email=email.strip().lower()).first()
        is not None
    )


def phone_exists_seeker(phone: str) -> bool:
    """True if *phone* is already registered by a seeker."""
    from models.user import User
    return User.query.filter_by(phone=phone.strip()).first() is not None


# =============================================================
# SAFE REDIRECT HELPER
# =============================================================

def safe_next_url(default_endpoint: str) -> str:
    """
    Return the 'next' query-string URL if it is a relative path
    (prevents open-redirect attacks), otherwise fall back to
    url_for(default_endpoint).
    """
    from urllib.parse import urlparse, urljoin
    from flask import request, url_for

    next_url = request.args.get("next") or request.form.get("next")
    if next_url:
        # Allow only relative URLs (same host)
        parsed = urlparse(next_url)
        if not parsed.netloc and not parsed.scheme:
            return next_url
    return url_for(default_endpoint)