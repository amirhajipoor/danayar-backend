import logging
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, status

from app.rag.dependencies import TitleField, validate_document_file
from app.rag.exceptions import (
    DocumentConversionError,
    DocumentIndexingError,
    DuplicateDocumentError,
    EmptyDocumentError,
    UnsupportedFileTypeError,
)
from app.rag.messages import message
from app.rag.services.orchestrator import Orchestrator

rag_router = APIRouter(prefix="/rag", tags=["RAG"])
logger = logging.getLogger(__name__)


@rag_router.post("/documents", status_code=status.HTTP_201_CREATED)
async def create_documents(
    orchestrator: Annotated[Orchestrator, Depends()],
    title: Annotated[TitleField, Form()],
    content: Annotated[Optional[str], Form()] = None,
    file: Annotated[Optional[UploadFile], Depends(validate_document_file)] = None,
):
    try:
        document = await orchestrator.create_documents(title, content, file)
    except DuplicateDocumentError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=message("documents.errors.duplicate"),
        )
    except EmptyDocumentError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=message("documents.errors.empty"),
        )
    except (UnsupportedFileTypeError, DocumentConversionError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=message("documents.errors.conversion"),
        )
    except DocumentIndexingError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=message("documents.errors.indexing"),
        )
    except Exception:
        logger.exception("Unexpected failure while creating document")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=message("documents.errors.server"),
        )

    return {
        "message": message("documents.created"),
        "document_id": document.id,
        "status": document.status.value,
        "chunk_count": document.chunk_count,
    }
