# =============================================================
#  JSP – Job Spectrum Platform
#  models/admin.py
#
#  Admin accounts.  Rows in this table are NEVER created by
#  the application itself – the platform owner inserts them
#  manually via the SQL command provided in schema.sql.
# =============================================================

from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from models import db


class Admin(UserMixin, db.Model):
    """
    Platform administrator.

    Flask-Login integration notes
    ──────────────────────────────
    UserMixin provides: is_authenticated, is_active, is_anonymous,
    get_id().  get_id() returns str(self.id) by default.

    Because three separate user types share Flask-Login we prefix
    the id with 'admin-' inside get_id() so the user_loader can
    dispatch to the correct model.
    """

    __tablename__ = "admin"

    # ── Columns ──────────────────────────────────────────────

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    name = db.Column(
        db.String(120),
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

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True,
        comment="False = deactivated admin account",
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    # ── Relationships ─────────────────────────────────────────

    # One admin generates many activity-log entries
    activity_logs = db.relationship(
        "ActivityLog",
        back_populates="admin",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # ── Password helpers ──────────────────────────────────────

    def set_password(self, raw_password: str) -> None:
        """Hash *raw_password* and store it."""
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Return True if *raw_password* matches the stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    # ── Flask-Login ───────────────────────────────────────────

    def get_id(self) -> str:
        """
        Prefix with 'admin-' so the global user_loader can
        distinguish Admin rows from User and Employer rows.
        """
        return f"admin-{self.id}"

    # ── Dunder ────────────────────────────────────────────────

    def __repr__(self) -> str:
        return f"<Admin id={self.id} email={self.email!r}>"