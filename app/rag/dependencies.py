from typing import Annotated, Optional
from fastapi import File, UploadFile, HTTPException, status
from pydantic import StringConstraints
from app.rag.messages import message

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md", ".markdown"}


async def validate_document_file(
    file: Optional[UploadFile] = File(None),
) -> Optional[UploadFile]:
    if not file or not file.filename:
        return None

    # File mime type validation
    filename = file.filename.lower()
    if not any(filename.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=message("documents.validation.mime_type"),
        )

    # File size validation
    real_size = 0
    while chunk := await file.read(1024 * 1024):
        real_size += len(chunk)
        if real_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=message("documents.validation.file_size", 20),
            )

    await file.seek(0)
    return file


TitleField = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=254)
]
