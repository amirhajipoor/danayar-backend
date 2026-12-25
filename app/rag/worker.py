import logging
import signal
from threading import Event

from sqlmodel import Session

from app.core.database import SessionFactory
from app.rag.exceptions import EmptyDocumentError
from app.rag.repositories import DocumentRepository
from app.rag.services.chunking_service import ChunkingService
from app.rag.services.document_service import DocumentService
from app.rag.services.embedding_service import EmbeddingService
from app.rag.services.vector_store_service import VectorStoreService

logger = logging.getLogger(__name__)
POLL_INTERVAL_SECONDS = 1


def process_next_document(
    session: Session,
    chunker: ChunkingService,
    vector_store: VectorStoreService,
    embedding_model: str,
) -> bool:
    document = DocumentRepository(session).claim_next()
    if document is None:
        return False

    documents = DocumentService(session)
    try:
        chunks = chunker.split(document.content or "")
        if not chunks:
            raise EmptyDocumentError
        chunk_count = vector_store.add_document_chunks(
            document.id, document.title, chunks
        )
    except Exception as error:
        logger.error(
            "Indexing document %s failed (%s)", document.id, type(error).__name__
        )
        documents.mark_failed(document, "documents.errors.indexing")
    else:
        documents.mark_indexed(document, chunk_count, embedding_model)
    return True


def run_worker(stop: Event) -> None:
    embedding = EmbeddingService()
    chunker = ChunkingService()
    with VectorStoreService(embedding.get_embedding_function()) as vector_store:
        with SessionFactory() as session:
            DocumentRepository(session).requeue_interrupted()

        logger.info("Document indexing worker started")
        while not stop.is_set():
            with SessionFactory() as session:
                processed = process_next_document(
                    session, chunker, vector_store, embedding.model
                )
            if not processed:
                stop.wait(POLL_INTERVAL_SECONDS)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    stop = Event()

    def request_stop(signum, frame):
        stop.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    run_worker(stop)


if __name__ == "__main__":
    main()
