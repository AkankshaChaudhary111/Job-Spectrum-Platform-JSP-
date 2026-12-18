# =============================================================
#  JSP – Job Spectrum Platform
#  models/employer.py
# =============================================================

from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from models import db


class Employer(UserMixin, db.Model):
    """
    Company / employer account.

    An employer can post many jobs and receives applications
    through those jobs.
    """

    __tablename__ = "employers"

    __table_args__ = (
        db.Index("idx_employer_city",      "city"),
        db.Index("idx_employer_industry",  "industry"),
        db.Index("idx_employer_suspended", "is_suspended"),
    )

    # ── Primary key ───────────────────────────────────────────

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    # ── Identity ──────────────────────────────────────────────

    company_name = db.Column(
        db.String(200),
        nullable=False,
    )

    email = db.Column(
        db.String(191),
        nullable=False,
        unique=True,
        index=True,
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False,
    )

    phone = db.Column(
        db.String(20),
        nullable=False,
    )

    # ── Location ──────────────────────────────────────────────

    address = db.Column(
        db.Text,
        nullable=False,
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

    # ── Company details ───────────────────────────────────────

    industry = db.Column(
        db.String(150),
        nullable=False,
        default="",
    )

    website = db.Column(
        db.String(255),
        nullable=True,
    )

    company_logo = db.Column(
        db.String(255),
        nullable=True,
        comment="Relative path: static/uploads/logos/<filename>",
    )

    about = db.Column(
        db.Text,
        nullable=True,
    )

    # ── Admin-controlled flags ────────────────────────────────

    is_verified = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        comment="Set to True by admin after verification",
    )

    is_suspended = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        comment="Set to True by admin to suspend the account",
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

    # One employer → many jobs
    jobs = db.relationship(
        "Job",
        back_populates="employer",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # One employer → many applications (via jobs, denormalised FK)
    applications = db.relationship(
        "Application",
        back_populates="employer",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # ── Password helpers ──────────────────────────────────────

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    # ── Flask-Login ───────────────────────────────────────────

    def get_id(self) -> str:
        return f"employer-{self.id}"

    # ── Computed helpers ──────────────────────────────────────

    @property
    def active_job_count(self) -> int:
        """Number of currently active job postings."""
        return self.jobs.filter_by(is_active=True).count()

    @property
    def total_applications_received(self) -> int:
        """Total applications across all jobs."""
        return self.applications.count()

    # ── Dunder ────────────────────────────────────────────────

    def __repr__(self) -> str:
        return f"<Employer id={self.id} company={self.company_name!r}>"