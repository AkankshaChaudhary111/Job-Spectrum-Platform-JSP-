# =============================================================
#  JSP – Job Spectrum Platform
#  models/application.py
# =============================================================

from datetime import datetime
from models import db

APPLICATION_STATUSES = [
    "Pending",
    "Reviewed",
    "Shortlisted",
    "Interview Scheduled",
    "Hired",
    "Rejected",
]

# Status → Bootstrap colour class (used in Jinja templates)
STATUS_BADGE_CLASS = {
    "Pending":            "warning",
    "Reviewed":           "info",
    "Shortlisted":        "primary",
    "Interview Scheduled":"secondary",
    "Hired":              "success",
    "Rejected":           "danger",
}


class Application(db.Model):
    """
    Records a job-seeker applying to a specific job.

    Unique constraint on (user_id, job_id) prevents duplicate
    applications at the database level – the route also checks
    this before INSERT but the DB constraint is the final guard.

    employer_id is stored denormalised so the employer dashboard
    can list 'all my applications' with a single-table query
    instead of a double join.

    resume_snapshot  –  path to the resume as it existed at
    apply-time.  The user may update their resume later; this
    column preserves what the employer actually received.
    """

    __tablename__ = "applications"

    __table_args__ = (
        # Prevent a user from applying to the same job twice
        db.UniqueConstraint("user_id", "job_id", name="uq_application"),
        db.Index("idx_app_user",     "user_id"),
        db.Index("idx_app_job",      "job_id"),
        db.Index("idx_app_employer", "employer_id"),
        db.Index("idx_app_status",   "status"),
        db.Index("idx_app_applied",  "applied_at"),
    )

    # ── Primary key ───────────────────────────────────────────

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    # ── Foreign keys ──────────────────────────────────────────

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )

    job_id = db.Column(
        db.Integer,
        db.ForeignKey("jobs.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )

    employer_id = db.Column(
        db.Integer,
        db.ForeignKey("employers.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
        comment="Denormalised FK for single-table employer queries",
    )

    # ── Application payload ───────────────────────────────────

    cover_note = db.Column(
        db.Text,
        nullable=True,
    )

    status = db.Column(
        db.Enum(*APPLICATION_STATUSES),
        nullable=False,
        default="Pending",
    )

    resume_snapshot = db.Column(
        db.String(255),
        nullable=True,
        comment="Resume path at time of application",
    )

    # ── Timestamps ────────────────────────────────────────────

    applied_at = db.Column(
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

    user = db.relationship(
        "User",
        back_populates="applications",
    )

    job = db.relationship(
        "Job",
        back_populates="applications",
    )

    employer = db.relationship(
        "Employer",
        back_populates="applications",
    )

    # ── Helpers ───────────────────────────────────────────────

    @property
    def badge_class(self) -> str:
        """Bootstrap colour class for this status."""
        return STATUS_BADGE_CLASS.get(self.status, "secondary")

    def update_status(self, new_status: str) -> None:
        """
        Change application status.
        Raises ValueError for unknown statuses so the route
        can return a 400 rather than silently corrupting data.
        """
        if new_status not in APPLICATION_STATUSES:
            raise ValueError(
                f"Invalid status {new_status!r}. "
                f"Must be one of: {APPLICATION_STATUSES}"
            )
        self.status = new_status

    # ── Dunder ────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"<Application id={self.id} "
            f"user_id={self.user_id} "
            f"job_id={self.job_id} "
            f"status={self.status!r}>"
        )