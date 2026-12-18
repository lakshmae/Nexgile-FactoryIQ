import os
import re
import uuid
from pathlib import Path
from fastapi import HTTPException, UploadFile, status

from app.config import get_settings

settings = get_settings()

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".csv",
    ".txt",
    ".md",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".svg",
    ".step",
    ".stp",
    ".iges",
    ".dxf",
    ".dwg",
    ".zip",
}

PREVIEWABLE_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".txt", ".csv", ".md"}


def sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename or "upload.bin")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:180] or "upload.bin"


async def save_upload_file(upload_file: UploadFile, subfolder: str = "documents") -> dict:
    if not upload_file or not upload_file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file provided.")

    safe_original = sanitize_filename(upload_file.filename)
    ext = Path(safe_original).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    content = await upload_file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    target_dir = settings.upload_path / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}_{safe_original}"
    dest_path = target_dir / unique_name

    # Verify resolved path stays inside upload_path
    resolved_dest = dest_path.resolve()
    resolved_root = settings.upload_path.resolve()
    if not str(resolved_dest).startswith(str(resolved_root)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path.")

    with open(resolved_dest, "wb") as f:
        f.write(content)

    return {
        "file_name": safe_original,
        "stored_file_name": unique_name,
        "file_path": str(Path(subfolder) / unique_name).replace("\\", "/"),
        "mime_type": upload_file.content_type or "application/octet-stream",
        "file_size_bytes": len(content),
    }


def resolve_upload_path(relative_path: str) -> Path:
    root = settings.upload_path.resolve()
    candidate = (root / relative_path).resolve()
    if not str(candidate).startswith(str(root)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid file path access.")
    if not candidate.exists() or not candidate.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded file not found.")
    return candidate
