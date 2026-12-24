import asyncio
import io

import pytest
from fastapi import HTTPException, UploadFile
from sqlmodel import select

from app.rag.exceptions import DocumentConversionError, UnsupportedFileTypeError
from app.rag.models import Document, DocumentStatus
from app.rag.routes import create_documents
from app.rag.services.embedding_service import EmbeddingService
from app.rag.services.markdown_service import MarkdownService
from app.rag.services.orchestrator import Orchestrator
from app.rag.services.vector_store_service import VectorStoreService


def make_upload(filename: str, data: bytes, content_type: str) -> UploadFile:
    return UploadFile(
        filename=filename,
        file=io.BytesIO(data),
        headers={"content-type": content_type},
    )


@pytest.fixture
def mock_pipeline(monkeypatch):
    captured = {}

    def fake_init(self, *args, **kwargs):
        self.model = "text-embedding-3-small"

    def fake_convert(self, filename, data):
        return "# عنوان سند\n\nمتن فارسی آزمایشی برای جستجو."

    def fake_embedding_function(self):
        return object()

    def fake_add_chunks(self, document_id, title, chunks):
        captured["document_id"] = document_id
        captured["title"] = title
        captured["chunks"] = chunks
        return len(chunks)

    monkeypatch.setattr(EmbeddingService, "__init__", fake_init)
    monkeypatch.setattr(EmbeddingService, "get_embedding_function", fake_embedding_function)
    monkeypatch.setattr(MarkdownService, "convert", fake_convert)
    monkeypatch.setattr(VectorStoreService, "add_document_chunks", fake_add_chunks)
    return captured


def test_create_document_from_pdf_indexes_chunks(session, mock_pipeline):
    orchestrator = Orchestrator(session)
    upload = make_upload("sample.pdf", b"%PDF-1.4 fake", "application/pdf")

    response = asyncio.run(create_documents(orchestrator, "سند نمونه", None, upload))

    assert response["status"] == DocumentStatus.INDEXED.value
    assert response["document_id"]
    assert response["chunk_count"] >= 1

    document = session.get(Document, response["document_id"])
    assert document is not None
    assert document.title == "سند نمونه"
    assert document.source == "sample.pdf"
    assert document.mime_type == "application/pdf"
    assert document.content == "# عنوان سند\n\nمتن فارسی آزمایشی برای جستجو."
    assert document.status == DocumentStatus.INDEXED
    assert document.chunk_count == response["chunk_count"]
    assert document.embedding_model == "text-embedding-3-small"
    assert document.indexed_at is not None
    assert mock_pipeline["document_id"] == document.id
    assert mock_pipeline["title"] == "سند نمونه"
    assert len(mock_pipeline["chunks"]) == document.chunk_count


def test_create_document_from_text_content(session, mock_pipeline):
    orchestrator = Orchestrator(session)

    response = asyncio.run(
        create_documents(orchestrator, "متن دستی", "متن فارسی ارسالی", None)
    )

    document = session.get(Document, response["document_id"])
    assert document is not None
    assert document.content == "متن فارسی ارسالی"
    assert document.source == "text"
    assert document.status == DocumentStatus.INDEXED
    assert document.size_bytes == len("متن فارسی ارسالی".encode("utf-8"))


def test_create_document_rejects_duplicate_content(session, mock_pipeline):
    orchestrator = Orchestrator(session)
    upload = make_upload("sample.pdf", b"%PDF-1.4 fake", "application/pdf")

    asyncio.run(create_documents(orchestrator, "اول", None, upload))

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            create_documents(
                orchestrator,
                "دوم",
                None,
                make_upload("sample.pdf", b"%PDF-1.4 fake", "application/pdf"),
            )
        )

    assert error.value.status_code == 409
    documents = session.exec(select(Document)).all()
    assert len(documents) == 1


def test_create_document_rejects_empty_input(session, mock_pipeline):
    orchestrator = Orchestrator(session)

    with pytest.raises(HTTPException) as error:
        asyncio.run(create_documents(orchestrator, "خالی", "   ", None))

    assert error.value.status_code == 422


def test_create_document_maps_conversion_error(session, monkeypatch):
    def fail_convert(self, filename, data):
        raise DocumentConversionError("invalid pdf")

    monkeypatch.setattr(MarkdownService, "convert", fail_convert)
    orchestrator = Orchestrator(session)
    upload = make_upload("broken.pdf", b"not a pdf", "application/pdf")

    with pytest.raises(HTTPException) as error:
        asyncio.run(create_documents(orchestrator, "خراب", None, upload))

    assert error.value.status_code == 422
    assert session.exec(select(Document)).first() is None


def test_create_document_marks_failed_on_indexing_error(session, monkeypatch):
    def fake_convert(self, filename, data):
        return "# سند"

    def fake_init(self, *args, **kwargs):
        self.model = "text-embedding-3-small"

    def fake_embedding_function(self):
        return object()

    def fail_add_chunks(self, document_id, title, chunks):
        raise RuntimeError("chroma unavailable")

    monkeypatch.setattr(MarkdownService, "convert", fake_convert)
    monkeypatch.setattr(EmbeddingService, "__init__", fake_init)
    monkeypatch.setattr(EmbeddingService, "get_embedding_function", fake_embedding_function)
    monkeypatch.setattr(VectorStoreService, "add_document_chunks", fail_add_chunks)
    orchestrator = Orchestrator(session)
    upload = make_upload("sample.pdf", b"%PDF-1.4 fake", "application/pdf")

    with pytest.raises(HTTPException) as error:
        asyncio.run(create_documents(orchestrator, "خطا", None, upload))

    assert error.value.status_code == 502
    document = session.exec(select(Document)).first()
    assert document is not None
    assert document.status == DocumentStatus.FAILED
    assert "chroma unavailable" in document.error_message


def test_markdown_service_reads_markdown_file():
    service = MarkdownService()

    result = service.convert("note.md", "سلام دنیا".encode("utf-8"))

    assert result == "سلام دنیا"


def test_markdown_service_rejects_unsupported_extension():
    service = MarkdownService()

    with pytest.raises(UnsupportedFileTypeError):
        service.convert("file.txt", b"text")
