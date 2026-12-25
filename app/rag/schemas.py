from pydantic import BaseModel

from app.rag.models import DocumentStatus


class DocumentStatusResponse(BaseModel):
    document_id: str
    status: DocumentStatus
    chunk_count: int
    error_key: str | None = None


class DocumentAcceptedResponse(DocumentStatusResponse):
    message: str
