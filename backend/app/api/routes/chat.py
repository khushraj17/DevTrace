import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.repository import Repository
from app.schemas.chat import ChatRequest, ChatResponse

from app.services.rag.rag_service import get_rag_service
from app.services.llm.llm_service import LLMServiceError


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/repositories",
    tags=["Chat"],
)


@router.post(
    "/{repository_id}/chat",
    response_model=ChatResponse,
)
def chat_with_repository(
    repository_id: UUID,
    request: ChatRequest,
    db: Session = Depends(get_db),
):

    # 1. Find repository
    repository = db.get(Repository, repository_id)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Repository not found.",
        )

    # 2. Check indexing status
    if repository.status != "completed":
        raise HTTPException(
            status_code=409,
            detail=(
                "Repository indexing is not completed. "
                f"Current status: {repository.status}"
            ),
        )

    # 3. Execute RAG pipeline
    try:
        rag_service = get_rag_service()

        return rag_service.ask(
            db=db,
            repository=repository,
            question=request.message,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except LLMServiceError as exc:
        logger.exception("LLM request failed.")

        raise HTTPException(
            status_code=502,
            detail="Failed to generate an answer.",
        ) from exc

    except Exception as exc:
        logger.exception("Repository chat failed.")

        raise HTTPException(
            status_code=500,
            detail="Failed to process the chat request.",
        ) from exc