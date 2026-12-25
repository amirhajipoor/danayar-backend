from threading import Event

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, SQLModel, create_engine

from app.core.database import get_session
from app.rag.config import config
from app.rag.exceptions import UnsupportedFileTypeError
from app.rag.models import Document, DocumentStatus
from app.rag.repositories import DocumentRepository
from app.rag.routes import rag_router
from app.rag.services.embedding_service import EmbeddingService
from app.rag.services.markdown_service import MarkdownService
from app.rag import worker


@pytest_asyncio.fixture
async def rag_app(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'rag.db'}",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)
    monkeypatch.setattr(worker, "SessionFactory", sessions)
    monkeypatch.setitem(config["vector_store"]["qdrant"], "url", None)
    monkeypatch.setitem(config["vector_store"]["qdrant"], "path", str(tmp_path / "qdrant"))
    monkeypatch.setitem(config["openai"], "vector_dimension", 3)
    monkeypatch.setitem(config["openai"], "api_key", "test-key")

    app = FastAPI()
    app.include_router(rag_router)

    async def override_session():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client, sessions
    engine.dispose()


class StopWhenIdle(Event):
    def wait(self, timeout=None):
        self.set()
        return True


@pytest.mark.asyncio
async def test_upload_queues_and_worker_recovers_interrupted_indexing(rag_app, monkeypatch):
    client, sessions = rag_app
    embedded = []

    class Embeddings:
        def embed_documents(self, chunks):
            embedded.extend(chunks)
            return [[1.0, 0.0, 0.0] for _ in chunks]

    monkeypatch.setattr(EmbeddingService, "get_embedding_function", lambda self: Embeddings())
    markdown = "# عنوان سند\n\nمتن فارسی آزمایشی برای جستجو."
    upload = await client.post(
        "/rag/documents",
        data={"title": "سند نمونه"},
        files={"file": ("sample.md", markdown.encode(), "text/markdown")},
    )

    assert upload.status_code == 202
    accepted = upload.json()
    document_id = accepted["document_id"]
    assert accepted["status"] == "pending"
    assert accepted["chunk_count"] == 0
    assert embedded == []
    location = upload.headers["location"]
    assert (await client.get(location)).json()["status"] == "pending"

    with sessions() as session:
        picked = DocumentRepository(session).claim_next()
        assert picked.id == document_id
        assert picked.content == markdown
        assert picked.mime_type == "text/markdown"
    assert (await client.get(location)).json()["status"] == "processing"

    worker.run_worker(StopWhenIdle())

    result = (await client.get(location)).json()
    assert result["status"] == "indexed"
    assert result["chunk_count"] == len(embedded) > 0
    with sessions() as session:
        document = session.get(Document, document_id)
        assert document.embedding_model == config["openai"]["embedding_model"]
        assert document.indexed_at is not None


@pytest.mark.asyncio
async def test_worker_records_safe_failure_and_continues(rag_app, monkeypatch):
    client, sessions = rag_app

    class Embeddings:
        def embed_documents(self, chunks):
            if "fail" in chunks:
                raise RuntimeError("private provider details")
            return [[1.0, 0.0, 0.0] for _ in chunks]

    monkeypatch.setattr(EmbeddingService, "get_embedding_function", lambda self: Embeddings())
    first = await client.post("/rag/documents", data={"title": "First", "content": "fail"})
    second = await client.post("/rag/documents", data={"title": "Second", "content": "works"})
    assert first.status_code == second.status_code == 202

    worker.run_worker(StopWhenIdle())

    assert (await client.get(first.headers["location"])).json() == {
        "document_id": first.json()["document_id"],
        "status": "failed",
        "chunk_count": 0,
        "error_key": "documents.errors.indexing",
    }
    assert (await client.get(second.headers["location"])).json()["status"] == "indexed"
    with sessions() as session:
        failed = session.get(Document, first.json()["document_id"])
        assert failed.status == DocumentStatus.FAILED
        assert failed.error_message == "documents.errors.indexing"


@pytest.mark.asyncio
async def test_upload_rejects_duplicate_content(rag_app):
    client, _ = rag_app
    first = await client.post("/rag/documents", data={"title": "اول", "content": "متن"})
    duplicate = await client.post("/rag/documents", data={"title": "دوم", "content": "متن"})
    assert first.status_code == 202
    assert duplicate.status_code == 409


@pytest.mark.asyncio
async def test_upload_rejects_empty_input(rag_app):
    client, _ = rag_app
    response = await client.post("/rag/documents", data={"title": "خالی", "content": "   "})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_upload_rejects_invalid_file(rag_app):
    client, _ = rag_app
    response = await client.post(
        "/rag/documents",
        data={"title": "خراب"},
        files={"file": ("broken.pdf", b"not a pdf", "application/pdf")},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_document_status_returns_not_found(rag_app):
    client, _ = rag_app
    assert (await client.get("/rag/documents/missing")).status_code == 404


def test_markdown_service_reads_markdown_file():
    assert MarkdownService().convert("note.md", "سلام دنیا".encode()) == "سلام دنیا"


def test_markdown_service_rejects_unsupported_extension():
    with pytest.raises(UnsupportedFileTypeError):
        MarkdownService().convert("file.txt", b"text")
