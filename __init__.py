# =============================================================
#  JSP – Job Spectrum Platform
#  models/__init__.py
#
#  Initialises the shared SQLAlchemy db instance and exposes
#  every model so the rest of the application can import from
#  a single location:
#
#      from models import db, User, Employer, Job, ...
#
# =============================================================

from flask_sqlalchemy import SQLAlchemy

# Shared database instance – imported by app.py and every model
db = SQLAlchemy()

# ── Import order matters: tables with no FKs first ──────────
from models.admin        import Admin           # noqa: E402
from models.employer     import Employer        # noqa: E402
from models.user         import User            # noqa: E402
from models.job          import Job             # noqa: E402
from models.application  import Application     # noqa: E402
from models.saved_job    import SavedJob        # noqa: E402
from models.notification import Notification    # noqa: E402
from models.activity_log import ActivityLog     # noqa: E402

__all__ = [
    "db",
    "Admin",
    "Employer",
    "User",
    "Job",
    "Application",
    "SavedJob",
    "Notification",
    "ActivityLog",
]