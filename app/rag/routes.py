from typing import Annotated, Optional

from fastapi import (
    APIRouter,
    Depends,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)

from app.rag.dependencies import TitleField, validate_document_file
from app.rag.exceptions import (
    DocumentConversionError,
    DuplicateDocumentError,
    EmptyDocumentError,
    UnsupportedFileTypeError,
)
from app.rag.messages import message
from app.rag.models import DocumentStatus
from app.rag.schemas import DocumentAcceptedResponse, DocumentStatusResponse
from app.rag.services.orchestrator import Orchestrator
from app.core.logger import logger

rag_router = APIRouter(prefix="/rag", tags=["RAG"])


@rag_router.post("/documents", status_code=status.HTTP_202_ACCEPTED)
async def create_documents(
    request: Request,
    response: Response,
    orchestrator: Annotated[Orchestrator, Depends()],
    title: Annotated[TitleField, Form()],
    content: Annotated[Optional[str], Form()] = None,
    file: Annotated[Optional[UploadFile], Depends(validate_document_file)] = None,
) -> DocumentAcceptedResponse:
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
    except Exception:
        logger.exception("Unexpected failure while creating document")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=message("documents.errors.server"),
        )

    response.headers["Location"] = request.url_for(
        "get_document_status", document_id=document.id
    ).path
    return DocumentAcceptedResponse(
        message=message("documents.accepted"),
        document_id=document.id,
        status=document.status,
        chunk_count=document.chunk_count,
    )


@rag_router.get("/documents/{document_id}")
def get_document_status(
    document_id: str,
    orchestrator: Annotated[Orchestrator, Depends()],
) -> DocumentStatusResponse:
    document = orchestrator.document_service.get(document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=message("documents.errors.not_found"),
        )

    return DocumentStatusResponse(
        document_id=document.id,
        status=document.status,
        chunk_count=document.chunk_count,
        error_key="documents.errors.indexing"
        if document.status == DocumentStatus.FAILED
        else None,
    )
