# =============================================================
#  JSP – Job Spectrum Platform
#  models/notification.py
# =============================================================

from datetime import datetime
from models import db


class Notification(db.Model):
    """
    In-platform notification for a job seeker.

    Notifications are created by the application at key events:
      • Application status changed by employer
      • New job posted matching user's collar
      • Profile reminder (profile < 50 % complete)

    The `link` column is an optional relative URL so the
    frontend can render the notification as a clickable link.

    Marking as read: set is_read = True and commit.
    """

    __tablename__ = "notifications"

    __table_args__ = (
        db.Index("idx_notif_user",    "user_id"),
        db.Index("idx_notif_read",    "is_read"),
        db.Index("idx_notif_created", "created_at"),
    )

    # ── Primary key ───────────────────────────────────────────

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    # ── Foreign key ───────────────────────────────────────────

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )

    # ── Payload ───────────────────────────────────────────────

    message = db.Column(
        db.String(500),
        nullable=False,
    )

    link = db.Column(
        db.String(255),
        nullable=True,
        comment="Optional relative URL, e.g. /dashboard/applied-jobs",
    )

    is_read = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    # ── Timestamp ─────────────────────────────────────────────

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    # ── Relationship ──────────────────────────────────────────

    user = db.relationship(
        "User",
        back_populates="notifications",
    )

    # ── Class-level factory ───────────────────────────────────

    @classmethod
    def create(
        cls,
        user_id: int,
        message: str,
        link: str | None = None,
    ) -> "Notification":
        """
        Convenience factory.  Caller must add to session and commit.

        Usage::

            notif = Notification.create(
                user_id=user.id,
                message="Your application to Tata Motors was Shortlisted!",
                link="/dashboard/applied-jobs",
            )
            db.session.add(notif)
            db.session.commit()
        """
        return cls(user_id=user_id, message=message, link=link)

    def mark_read(self) -> None:
        """Mark this notification as read; caller must commit."""
        self.is_read = True

    # ── Dunder ────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"<Notification id={self.id} "
            f"user_id={self.user_id} "
            f"is_read={self.is_read}>"
        )