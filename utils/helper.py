from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLASS_LABELS_PATH = PROJECT_ROOT / "dataset" / "class_labels.json"
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "bmp", "webp"}


def load_class_labels() -> dict[str, dict[str, str | int]]:
    return json.loads(CLASS_LABELS_PATH.read_text(encoding="utf-8"))


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploaded_image(file: FileStorage, upload_folder: Path) -> Path:
    original_name = secure_filename(file.filename or "")
    extension = original_name.rsplit(".", 1)[1].lower()
    filename = f"{uuid4().hex}.{extension}"
    upload_folder.mkdir(parents=True, exist_ok=True)

    destination = upload_folder / filename
    file.save(destination)
    return destination
