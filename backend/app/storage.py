from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from .config import settings


def ensure_storage_dirs() -> None:
    for name in ("uploads", "generated", "upscaled"):
        (settings.storage_root / name).mkdir(parents=True, exist_ok=True)


def public_storage_url(kind: str, filename: str) -> str:
    return f"/storage/{kind}/{filename}"


async def save_upload(file: UploadFile) -> tuple[str, str]:
    ensure_storage_dirs()
    suffix = Path(file.filename or "upload.png").suffix.lower() or ".png"
    if suffix == ".jpeg":
        suffix = ".jpg"
    design_id = uuid4().hex
    filename = f"{design_id}{suffix}"
    target = settings.storage_root / "uploads" / filename

    content = await file.read()
    target.write_bytes(content)
    return design_id, filename


def find_stored_image(kind: str, design_id: str) -> Path | None:
    directory = settings.storage_root / kind
    for suffix in (".png", ".jpg", ".jpeg", ".webp"):
        candidate = directory / f"{design_id}{suffix}"
        if candidate.exists():
            return candidate
    return None
