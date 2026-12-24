from typing import Optional

from sqlmodel import Session

from app.core.utils import utcnow
from app.rag.models import Document, DocumentStatus
from app.rag.repositories import DocumentRepository


class DocumentService:
    def __init__(self, session: Session):
        self.repository = DocumentRepository(session)

    def get_by_content_hash(self, content_hash: str) -> Optional[Document]:
        return self.repository.get_by_content_hash(content_hash)

    def create(
        self,
        title: str,
        source: str,
        content: str,
        content_hash: str,
        mime_type: Optional[str],
        size_bytes: Optional[int],
    ) -> Document:
        document = Document(
            title=title,
            source=source,
            content=content,
            content_hash=content_hash,
            mime_type=mime_type,
            size_bytes=size_bytes,
            status=DocumentStatus.PENDING,
        )
        return self.repository.create(document)

    def mark_processing(self, document: Document) -> Document:
        document.status = DocumentStatus.PROCESSING
        document.updated_at = utcnow()
        return self.repository.update(document)

    def mark_indexed(
        self, document: Document, chunk_count: int, embedding_model: str
    ) -> Document:
        document.status = DocumentStatus.INDEXED
        document.chunk_count = chunk_count
        document.embedding_model = embedding_model
        document.indexed_at = utcnow()
        document.updated_at = utcnow()
        return self.repository.update(document)

    def mark_failed(self, document: Document, error_message: str) -> Document:
        document.status = DocumentStatus.FAILED
        document.error_message = error_message[:500]
        document.updated_at = utcnow()
        return self.repository.update(document)
