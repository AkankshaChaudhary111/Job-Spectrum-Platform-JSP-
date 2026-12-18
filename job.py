# =============================================================
#  JSP – Job Spectrum Platform
#  models/job.py
# =============================================================

from datetime import datetime, date
from models import db

COLLAR_CHOICES = [
    "Blue Collar",
    "White Collar",
    "Grey Collar",
    "Black Collar",
]

JOB_TYPE_CHOICES = [
    "Full Time",
    "Part Time",
    "Internship",
    "Contract",
    "Freelance",
]


class Job(db.Model):
    """
    A job posting created by an employer.

    is_active  – employer can toggle; False hides the job from seekers.
    is_flagged – set by admin to remove from public listing pending review.

    The `views` counter is incremented by the seeker route each time the
    job detail page is loaded (no authentication required to view).
    """

    __tablename__ = "jobs"

    __table_args__ = (
        db.Index("idx_job_employer", "employer_id"),
        db.Index("idx_job_collar",   "collar"),
        db.Index("idx_job_active",   "is_active"),
        db.Index("idx_job_flagged",  "is_flagged"),
        db.Index("idx_job_city",     "city"),
        db.Index("idx_job_posted",   "posted_at"),
    )

    # ── Primary key ───────────────────────────────────────────

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    # ── Foreign key ───────────────────────────────────────────

    employer_id = db.Column(
        db.Integer,
        db.ForeignKey("employers.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )

    # ── Job details ───────────────────────────────────────────

    title = db.Column(
        db.String(200),
        nullable=False,
    )

    company_name = db.Column(
        db.String(200),
        nullable=False,
        comment="Denormalised copy of employer.company_name for fast display",
    )

    location = db.Column(
        db.String(200),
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

    salary_range = db.Column(
        db.String(100),
        nullable=True,
        comment="e.g. ₹18,000 – ₹25,000/mo",
    )

    job_type = db.Column(
        db.Enum(*JOB_TYPE_CHOICES),
        nullable=False,
        default="Full Time",
    )

    collar = db.Column(
        db.Enum(*COLLAR_CHOICES),
        nullable=False,
        index=True,
    )

    description = db.Column(
        db.Text,
        nullable=False,
    )

    skills_required = db.Column(
        db.Text,
        nullable=True,
        comment="Comma-separated skill tags",
    )

    vacancies = db.Column(
        db.SmallInteger,
        nullable=False,
        default=1,
    )

    experience_required = db.Column(
        db.String(80),
        nullable=False,
        default="Fresher",
    )

    # ── Status flags ──────────────────────────────────────────

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True,
        comment="False = employer deactivated or expired",
    )

    is_flagged = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        comment="True = flagged by admin, hidden from seekers",
    )

    views = db.Column(
        db.Integer,
        nullable=False,
        default=0,
    )

    # ── Timestamps ────────────────────────────────────────────

    posted_at = db.Column(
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

    expires_at = db.Column(
        db.Date,
        nullable=True,
    )

    # ── Relationships ─────────────────────────────────────────

    # Many-to-one: many jobs belong to one employer
    employer = db.relationship(
        "Employer",
        back_populates="jobs",
    )

    # One job → many applications
    applications = db.relationship(
        "Application",
        back_populates="job",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # One job → many saved-job entries
    saved_by = db.relationship(
        "SavedJob",
        back_populates="job",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # ── Computed helpers ──────────────────────────────────────

    @property
    def application_count(self) -> int:
        """Live count of applications for this job."""
        return self.applications.count()

    @property
    def is_expired(self) -> bool:
        """True if expires_at is set and in the past."""
        if self.expires_at is None:
            return False
        return self.expires_at < date.today()

    @property
    def skills_list(self) -> list:
        """Return skills_required as a Python list."""
        if not self.skills_required:
            return []
        return [s.strip() for s in self.skills_required.split(",") if s.strip()]

    def increment_views(self) -> None:
        """Increment view counter; caller must commit."""
        self.views = (self.views or 0) + 1

    # ── Dunder ────────────────────────────────────────────────

    def __repr__(self) -> str:
        return f"<Job id={self.id} title={self.title!r} collar={self.collar!r}>"