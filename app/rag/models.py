from sqlmodel import SQLModel, Field
from app.core.utils import utcnow
from datetime import datetime
from typing import Optional
from enum import Enum
import uuid


class DocumentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"
    DELETED = "deleted"


class Document(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)

    title: str = Field(index=True)
    source: str
    content: Optional[str] = None
    content_hash: str = Field(index=True, unique=True)
    mime_type: Optional[str] = None
    size_bytes: Optional[int] = None

    status: DocumentStatus = Field(default=DocumentStatus.PENDING, index=True)
    error_message: Optional[str] = None

    chunk_count: int = 0
    embedding_model: Optional[str] = None

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    indexed_at: Optional[datetime] = None


class QueryLog(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    query_text: str
    top_k: int = 5
    retrieved_chunk_ids: Optional[str] = None
    answer: Optional[str] = None
    latency_ms: Optional[float] = None
    created_at: datetime = Field(default_factory=utcnow)
