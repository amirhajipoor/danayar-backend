import uuid
from typing import Optional

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.rag.config import config


class VectorStoreService:
    def __init__(
        self,
        embedding_function,
        path: Optional[str] = None,
        collection_name: Optional[str] = None,
        vector_size: Optional[int] = None,
    ):
        qdrant_config = config["vector_store"]["qdrant"]
        self.embedding_function = embedding_function
        self.url = qdrant_config["url"]
        self.api_key = qdrant_config["api_key"]
        self.path = path or qdrant_config["path"]
        self.collection_name = collection_name or qdrant_config["collection_name"]
        self.vector_size = vector_size or config["openai"]["vector_dimension"]
        self._client: Optional[QdrantClient] = None

    def _get_client(self) -> QdrantClient:
        if self._client is None:
            if self.url:
                self._client = QdrantClient(url=self.url, api_key=self.api_key)
            else:
                self._client = QdrantClient(path=self.path)
        return self._client

    def __enter__(self):
        self._get_client()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self._client is not None:
            self._client.close()
            self._client = None

    def _ensure_collection(self, client: QdrantClient) -> None:
        if not client.collection_exists(self.collection_name):
            client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size, distance=Distance.COSINE
                ),
            )

    def delete_document(self, document_id: str) -> None:
        client = self._get_client()
        self._ensure_collection(client)
        client.delete(
            collection_name=self.collection_name,
            points_selector=FilterSelector(
                filter=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id),
                        )
                    ]
                )
            ),
            wait=True,
        )

    def add_document_chunks(
        self, document_id: str, title: str, chunks: list[str]
    ) -> int:
        if not chunks:
            return 0

        embeddings = self.embedding_function.embed_documents(chunks)
        points = [
            PointStruct(
                id=str(
                    uuid.uuid5(uuid.NAMESPACE_URL, f"{document_id}:{index}")
                ),
                vector=embeddings[index],
                payload={
                    "document_id": document_id,
                    "title": title,
                    "chunk_index": index,
                    "text": chunk,
                },
            )
            for index, chunk in enumerate(chunks)
        ]
        client = self._get_client()
        self.delete_document(document_id)
        client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True,
        )
        return len(points)
