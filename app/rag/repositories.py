from typing import Optional

from sqlmodel import Session, select

from app.rag.models import Document


class DocumentRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_content_hash(self, content_hash: str) -> Optional[Document]:
        statement = select(Document).where(Document.content_hash == content_hash)
        return self.session.exec(statement).first()

    def create(self, document: Document) -> Document:
        self.session.add(document)
        self.session.commit()
        self.session.refresh(document)
        return document

    def update(self, document: Document) -> Document:
        self.session.add(document)
        self.session.commit()
        self.session.refresh(document)
        return document
