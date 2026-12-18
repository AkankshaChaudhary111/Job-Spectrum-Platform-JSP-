# =============================================================
#  JSP – Job Spectrum Platform
#  utils/file_helpers.py
#  Stage 10 – Secure File Upload Helpers
# =============================================================

from __future__ import annotations

import os
import uuid
from typing import Optional

from flask import current_app
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


ALLOWED_RESUME_EXTENSIONS = {"pdf", "doc", "docx"}
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png"}
ALLOWED_DOCUMENT_EXTENSIONS = {"pdf", "jpg", "jpeg", "png"}


def allowed_file(filename: str, allowed_extensions: set[str]) -> bool:
    return (
        bool(filename)
        and "." in filename
        and filename.rsplit(".", 1)[1].lower() in allowed_extensions
    )


def save_uploaded_file(
    file_obj: FileStorage,
    upload_folder: str,
    prefix: str,
    allowed_extensions: set[str],
) -> Optional[str]:
    if not file_obj or file_obj.filename == "":
        return None

    original_name = secure_filename(file_obj.filename)

    if not allowed_file(original_name, allowed_extensions):
        raise ValueError(
            f"Invalid file type. Allowed: {', '.join(sorted(allowed_extensions))}"
        )

    ext = original_name.rsplit(".", 1)[1].lower()
    unique_name = f"{prefix}_{uuid.uuid4().hex}.{ext}"

    upload_path = os.path.join(current_app.static_folder, "uploads", upload_folder)
    os.makedirs(upload_path, exist_ok=True)

    abs_path = os.path.join(upload_path, unique_name)
    file_obj.save(abs_path)

    return f"uploads/{upload_folder}/{unique_name}"


def delete_old_file(file_path: str | None) -> None:
    if not file_path:
        return

    abs_path = os.path.join(current_app.static_folder, file_path)

    try:
        if os.path.isfile(abs_path):
            os.remove(abs_path)
    except OSError:
        pass