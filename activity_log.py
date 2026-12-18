# =============================================================
#  JSP – Job Spectrum Platform
#  models/activity_log.py
# =============================================================

from datetime import datetime
from models import db

# Canonical action constants – import these in routes to avoid
# typos and keep the log vocabulary consistent.
ACTION_DELETE_JOB         = "DELETE_JOB"
ACTION_FLAG_JOB           = "FLAG_JOB"
ACTION_UNFLAG_JOB         = "UNFLAG_JOB"
ACTION_SUSPEND_USER       = "SUSPEND_USER"
ACTION_UNSUSPEND_USER     = "UNSUSPEND_USER"
ACTION_SUSPEND_EMPLOYER   = "SUSPEND_EMPLOYER"
ACTION_UNSUSPEND_EMPLOYER = "UNSUSPEND_EMPLOYER"
ACTION_VERIFY_EMPLOYER    = "VERIFY_EMPLOYER"
ACTION_VIEW_RESUME        = "VIEW_RESUME"
ACTION_DELETE_USER        = "DELETE_USER"
ACTION_DELETE_EMPLOYER    = "DELETE_EMPLOYER"
ACTION_ADMIN_LOGIN        = "ADMIN_LOGIN"
ACTION_ADMIN_LOGOUT       = "ADMIN_LOGOUT"

TARGET_JOB        = "job"
TARGET_USER       = "user"
TARGET_EMPLOYER   = "employer"
TARGET_APPLICATION = "application"
TARGET_ADMIN      = "admin"


class ActivityLog(db.Model):
    """
    Immutable audit trail of every admin action.

    Rows are INSERT-only from the application's perspective –
    no UPDATE or DELETE via Python code.  The admin panel
    displays a paginated, filterable view of this table.
    """

    __tablename__ = "activity_log"

    __table_args__ = (
        db.Index("idx_log_admin",     "admin_id"),
        db.Index("idx_log_action",    "action"),
        db.Index("idx_log_target",    "target_type", "target_id"),
        db.Index("idx_log_timestamp", "timestamp"),
    )

    # ── Primary key ───────────────────────────────────────────

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    # ── Foreign key ───────────────────────────────────────────

    admin_id = db.Column(
        db.Integer,
        db.ForeignKey("admin.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )

    # ── What happened ─────────────────────────────────────────

    action = db.Column(
        db.String(100),
        nullable=False,
        comment="e.g. DELETE_JOB, SUSPEND_USER – use ACTION_* constants",
    )

    target_type = db.Column(
        db.String(60),
        nullable=True,
        comment="Table/entity type, e.g. job / user / employer",
    )

    target_id = db.Column(
        db.Integer,
        nullable=True,
        comment="Primary key of the affected row",
    )

    detail = db.Column(
        db.String(500),
        nullable=True,
        comment="Human-readable description for the admin log view",
    )

    ip_address = db.Column(
        db.String(45),
        nullable=True,
        comment="Admin's IP address (supports IPv6)",
    )

    # ── Timestamp ─────────────────────────────────────────────

    timestamp = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        index=True,
    )

    # ── Relationship ──────────────────────────────────────────

    admin = db.relationship(
        "Admin",
        back_populates="activity_logs",
    )

    # ── Class-level factory ───────────────────────────────────

    @classmethod
    def log(
        cls,
        admin_id: int,
        action: str,
        target_type: str | None = None,
        target_id: int | None = None,
        detail: str | None = None,
        ip_address: str | None = None,
    ) -> "ActivityLog":
        """
        Factory method used by every admin route.
        Caller must add to session and commit.

        Usage in a route::

            from flask import request
            from models.activity_log import ActivityLog, ACTION_DELETE_JOB, TARGET_JOB

            entry = ActivityLog.log(
                admin_id   = current_user.id,
                action     = ACTION_DELETE_JOB,
                target_type= TARGET_JOB,
                target_id  = job.id,
                detail     = f"Deleted job '{job.title}' by {job.company_name}",
                ip_address = request.remote_addr,
            )
            db.session.add(entry)
            db.session.commit()
        """
        return cls(
            admin_id    = admin_id,
            action      = action,
            target_type = target_type,
            target_id   = target_id,
            detail      = detail,
            ip_address  = ip_address,
        )

    # ── Dunder ────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"<ActivityLog id={self.id} "
            f"admin_id={self.admin_id} "
            f"action={self.action!r} "
            f"target={self.target_type}:{self.target_id}>"
        )