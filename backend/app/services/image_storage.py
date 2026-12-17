import shutil

from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from backend.app.config import (
    ALLOWED_IMAGE_FORMATS,
    INSPECTION_STORAGE_DIR,
    STORAGE_ROOT,
)


def save_inspection_image(file: UploadFile) -> str:
    """Save a previously validated upload and return its relative path."""

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_IMAGE_FORMATS:
        raise ValueError("Unsupported image extension.")

    now = datetime.now().astimezone()

    directory = (
        INSPECTION_STORAGE_DIR
        / f"{now.year:04d}"
        / f"{now.month:02d}"
    )

    directory.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid4().hex}{extension}"

    destination = directory / filename

    file.file.seek(0)

    output = destination.open("xb")

    try:
        with output:
            shutil.copyfileobj(
                file.file,
                output,
                length=1024 * 1024,
            )

    except Exception:
        destination.unlink(missing_ok=True)
        raise

    return destination.relative_to(STORAGE_ROOT).as_posix()


def resolve_inspection_image(relative_path: str) -> Path:
    """Validate and resolve a stored inspection image path inside storage."""

    path = Path(relative_path)

    if path.is_absolute() or path.drive or ".." in path.parts:
        raise ValueError("Invalid inspection image path.")

    destination = (STORAGE_ROOT / path).resolve()

    allowed_directory = INSPECTION_STORAGE_DIR.resolve()

    if not destination.is_relative_to(allowed_directory):
        raise ValueError("Image path is outside inspection storage.")

    if destination.suffix.lower() not in ALLOWED_IMAGE_FORMATS:
        raise ValueError("Invalid inspection image extension.")

    return destination


def delete_inspection_image(relative_path: str) -> None:
    """Remove a stored inspection image within the inspection directory."""

    destination = resolve_inspection_image(relative_path)
    destination.unlink(missing_ok=True)