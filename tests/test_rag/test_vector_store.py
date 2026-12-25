from unittest.mock import patch

from app.rag.config import config
from app.rag.services.vector_store_service import VectorStoreService


def test_remote_qdrant_uses_url_and_key_without_opening_local_storage(monkeypatch):
    qdrant = config["vector_store"]["qdrant"]
    monkeypatch.setitem(qdrant, "url", "https://qdrant.example.test")
    monkeypatch.setitem(qdrant, "api_key", "test-key")

    with patch("app.rag.services.vector_store_service.QdrantClient") as client:
        with VectorStoreService(embedding_function=None) as store:
            store.delete_document("test-document")

        client.assert_called_once_with(
            url="https://qdrant.example.test", api_key="test-key"
        )
        client.return_value.delete.assert_called_once()
        client.return_value.close.assert_called_once()
