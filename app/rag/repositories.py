from typing import Optional

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.utils import utcnow
from app.rag.exceptions import DuplicateDocumentError
from app.rag.models import Document, DocumentStatus


class DocumentRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, document_id: str) -> Document | None:
        return self.session.get(Document, document_id)

    def get_by_content_hash(self, content_hash: str) -> Optional[Document]:
        statement = select(Document).where(Document.content_hash == content_hash)
        return self.session.exec(statement).first()

    def create(self, document: Document) -> Document:
        content_hash = document.content_hash
        self.session.add(document)
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            if existing := self.get_by_content_hash(content_hash):
                raise DuplicateDocumentError(existing.id) from None
            raise
        return document

    def claim_next(self) -> Document | None:
        statement = (
            select(Document)
            .where(Document.status == DocumentStatus.PENDING)
            .order_by(Document.created_at, Document.id)
            .limit(1)
        )
        document = self.session.exec(statement).first()
        if document is not None:
            document.status = DocumentStatus.PROCESSING
            document.updated_at = utcnow()
            self.session.commit()
        return document

    def requeue_interrupted(self) -> None:
        self.session.execute(
            update(Document)
            .where(Document.status == DocumentStatus.PROCESSING)
            .values(status=DocumentStatus.PENDING, updated_at=utcnow())
        )
        self.session.commit()

    def update(self, document: Document) -> Document:
        self.session.add(document)
        self.session.commit()
        return document
