import hashlib
from typing import Annotated, Optional

from fastapi import Depends, UploadFile
from sqlmodel import Session

from app.core.database import get_session
from app.rag.exceptions import (
    DocumentError,
    DocumentIndexingError,
    DuplicateDocumentError,
    EmptyDocumentError,
)
from app.rag.models import Document
from app.rag.services.chunking_service import ChunkingService
from app.rag.services.document_service import DocumentService
from app.rag.services.embedding_service import EmbeddingService
from app.rag.services.markdown_service import MarkdownService
from app.rag.services.vector_store_service import VectorStoreService


class Orchestrator:
    def __init__(self, session: Annotated[Session, Depends(get_session)]):
        self.session = session
        self.document_service = DocumentService(session)
        self.markdown_service = MarkdownService()
        self.chunking_service = ChunkingService()

    def _build_embedding_service(self) -> EmbeddingService:
        return EmbeddingService()

    def _build_vector_store_service(
        self, embedding_service: EmbeddingService
    ) -> VectorStoreService:
        return VectorStoreService(embedding_service.get_embedding_function())

    async def create_documents(
        self,
        title: str,
        content: Optional[str],
        file: Optional[UploadFile],
    ) -> Document:
        raw_file = await file.read() if file is not None else None
        filename = file.filename if file is not None else None
        mime_type = file.content_type if file is not None else None
        text_content = content.strip() if content and content.strip() else None

        if raw_file is None and text_content is None:
            raise EmptyDocumentError

        hash_source = (
            raw_file if raw_file is not None else text_content.encode("utf-8")
        )
        content_hash = hashlib.sha256(hash_source).hexdigest()

        existing = self.document_service.get_by_content_hash(content_hash)
        if existing is not None:
            raise DuplicateDocumentError(existing.id)

        markdown_parts = []
        if raw_file is not None:
            markdown_parts.append(self.markdown_service.convert(filename, raw_file))
        if text_content is not None:
            markdown_parts.append(text_content)

        markdown_text = "\n\n".join(
            part.strip() for part in markdown_parts if part and part.strip()
        ).strip()

        if not markdown_text:
            raise EmptyDocumentError

        document = self.document_service.create(
            title=title,
            source=filename or "text",
            content=markdown_text,
            content_hash=content_hash,
            mime_type=mime_type or ("text/markdown" if filename else "text/plain"),
            size_bytes=(
                len(raw_file)
                if raw_file is not None
                else len(text_content.encode("utf-8"))
            ),
        )
        self.document_service.mark_processing(document)

        try:
            chunks = self.chunking_service.split(markdown_text)
            if not chunks:
                raise EmptyDocumentError

            embedding_service = self._build_embedding_service()
            vector_store_service = self._build_vector_store_service(
                embedding_service
            )
            chunk_count = vector_store_service.add_document_chunks(
                document.id, title, chunks
            )
            return self.document_service.mark_indexed(
                document, chunk_count, embedding_service.model
            )
        except DocumentError as error:
            self.document_service.mark_failed(document, str(error))
            raise
        except Exception as error:
            self.document_service.mark_failed(document, str(error))
            raise DocumentIndexingError(str(error)) from error
