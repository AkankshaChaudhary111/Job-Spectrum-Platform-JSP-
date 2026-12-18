# =============================================================
#  JSP – Job Spectrum Platform
#  models/user.py
# =============================================================

from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from models import db

# Valid collar choices – kept in sync with schema ENUM
COLLAR_CHOICES = [
    "Blue Collar",
    "White Collar",
    "Grey Collar",
    "Black Collar",
]


class User(UserMixin, db.Model):
    """
    Job-seeker account.

    Profile completeness is calculated dynamically via the
    `profile_completion_pct` property so the dashboard always
    shows a live value without a stale cached column.

    The `collar_selected` boolean flag drives the post-login
    redirect: if False → /select-collar, else → /dashboard.
    """

    __tablename__ = "users"

    __table_args__ = (
        db.Index("idx_user_collar",     "collar"),
        db.Index("idx_user_city",       "city"),
        db.Index("idx_user_suspended",  "is_suspended"),
        db.Index("idx_user_collar_sel", "collar_selected"),
    )

    # ── Primary key ───────────────────────────────────────────

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    # ── Core identity ─────────────────────────────────────────

    full_name = db.Column(
        db.String(150),
        nullable=False,
    )

    fathers_name = db.Column(
        db.String(150),
        nullable=False,
        default="",
    )

    email = db.Column(
        db.String(191),
        nullable=False,
        unique=True,
        index=True,
    )

    phone = db.Column(
        db.String(20),
        nullable=False,
        unique=True,
        index=True,
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False,
    )

    date_of_birth = db.Column(
        db.Date,
        nullable=True,
    )

    # ── Address ───────────────────────────────────────────────

    address = db.Column(
        db.Text,
        nullable=True,
    )

    city = db.Column(
        db.String(100),
        nullable=False,
        default="",
    )

    state = db.Column(
        db.String(100),
        nullable=False,
        default="",
    )

    # ── Academic records ──────────────────────────────────────

    qualification = db.Column(
        db.String(150),
        nullable=False,
        default="",
        comment="e.g. Graduate, ITI, 12th Pass",
    )

    field_of_study = db.Column(
        db.String(150),
        nullable=False,
        default="",
    )

    marks_10th = db.Column(
        db.Numeric(5, 2),
        nullable=True,
        comment="Percentage, e.g. 87.40",
    )

    marks_12th = db.Column(
        db.Numeric(5, 2),
        nullable=True,
        comment="Percentage, e.g. 82.00",
    )

    college_cpi = db.Column(
        db.Numeric(3, 2),
        nullable=True,
        comment="College CPI / CGPA out of 10",
    )

    # ── Career profile ────────────────────────────────────────

    collar = db.Column(
        db.Enum(*COLLAR_CHOICES),
        nullable=True,
        index=True,
        comment="Set on /select-collar page",
    )

    skills = db.Column(
        db.Text,
        nullable=True,
        comment="Comma-separated skill tags",
    )

    experience_years = db.Column(
        db.SmallInteger,
        nullable=False,
        default=0,
    )

    current_employer = db.Column(
        db.String(200),
        nullable=True,
    )

    experience_detail = db.Column(
        db.Text,
        nullable=True,
    )

    # ── Uploaded file paths ───────────────────────────────────
    # Each column stores a relative path like:
    #   static/uploads/resumes/uuid4_filename.pdf

    photo = db.Column(
        db.String(255),
        nullable=True,
    )

    resume = db.Column(
        db.String(255),
        nullable=True,
    )

    transcript = db.Column(
        db.String(255),
        nullable=True,
        comment="College marksheet or 10th/12th certificate",
    )

    # ── Account flags ─────────────────────────────────────────

    is_suspended = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    collar_selected = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        comment="True once user completes /select-collar",
    )

    # ── Timestamps ────────────────────────────────────────────

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # ── Relationships ─────────────────────────────────────────

    # One user → many applications
    applications = db.relationship(
        "Application",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # One user → many saved jobs
    saved_jobs = db.relationship(
        "SavedJob",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # One user → many notifications
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # ── Password helpers ──────────────────────────────────────

    def set_password(self, raw_password: str) -> None:
        """Hash *raw_password* and persist."""
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Return True if *raw_password* matches stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    # ── Flask-Login ───────────────────────────────────────────

    def get_id(self) -> str:
        """Prefixed so the global user_loader routes correctly."""
        return f"user-{self.id}"

    # ── Profile-completion helpers ────────────────────────────

    # List of (column_name, weight) tuples.
    # Total weights must sum to 100.
    _COMPLETION_FIELDS = [
        ("full_name",         10),
        ("email",             10),
        ("phone",              5),
        ("address",            5),
        ("qualification",      5),
        ("skills",             10),
        ("experience_detail",  10),
        ("photo",             10),
        ("resume",            15),
        ("transcript",        10),
        ("collar",            10),
    ]

    @property
    def profile_completion_pct(self) -> int:
        """
        Return profile completion as an integer percentage (0-100).
        Calculated live from actual column values – never stored.
        """
        earned = 0
        for field, weight in self._COMPLETION_FIELDS:
            value = getattr(self, field, None)
            if value:
                earned += weight
        return earned

    # ── Skills helper ─────────────────────────────────────────

    @property
    def skills_list(self) -> list:
        """Return skills as a Python list (split on comma)."""
        if not self.skills:
            return []
        return [s.strip() for s in self.skills.split(",") if s.strip()]

    # ── Notification helper ───────────────────────────────────

    @property
    def unread_notification_count(self) -> int:
        return self.notifications.filter_by(is_read=False).count()

    # ── Dunder ────────────────────────────────────────────────

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"