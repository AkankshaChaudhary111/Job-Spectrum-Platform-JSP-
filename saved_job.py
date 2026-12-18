# =============================================================
#  JSP – Job Spectrum Platform
#  models/saved_job.py
# =============================================================

from datetime import datetime
from models import db


class SavedJob(db.Model):
    """
    A job bookmarked by a seeker.

    The unique constraint on (user_id, job_id) mirrors the
    schema and prevents a user from saving the same job twice.
    The route checks existence first, but the DB constraint is
    the authoritative guard.
    """

    __tablename__ = "saved_jobs"

    __table_args__ = (
        db.UniqueConstraint("user_id", "job_id", name="uq_saved"),
        db.Index("idx_saved_user", "user_id"),
        db.Index("idx_saved_job",  "job_id"),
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

    # ── Timestamp ─────────────────────────────────────────────

    saved_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    # ── Relationships ─────────────────────────────────────────

    user = db.relationship(
        "User",
        back_populates="saved_jobs",
    )

    job = db.relationship(
        "Job",
        back_populates="saved_by",
    )

    # ── Dunder ────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"<SavedJob id={self.id} "
            f"user_id={self.user_id} "
            f"job_id={self.job_id}>"
        )