from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.repository import (
    RepositoryIngestRequest,
    RepositoryIngestResponse,
)
from app.services.ingestion.dependencies import get_ingestion_service


from uuid import UUID

from sqlalchemy import select
from app.models.repository import Repository
from app.schemas.repository import RepositoryResponse

from app.services.ingestion.workspace_service import WorkspaceService

workspace_service = WorkspaceService()

router = APIRouter(
    prefix="/repositories",
    tags=["Repositories"],
)





@router.post(
    "/ingest",
    response_model=RepositoryIngestResponse,
)
def ingest_repository(
    request: RepositoryIngestRequest,
    db: Session = Depends(get_db),
    ingestion_service = Depends(get_ingestion_service),
):
    try:
        result = ingestion_service.ingest_repository(
            db=db,
            github_url=str(request.github_url),
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Repository ingestion failed.",
        ) from exc

    

@router.get("")
def list_repositories(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):

    if skip < 0:
        raise HTTPException(
            status_code=400,
            detail="Skip cannot be negative.",
        )

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100.",
        )

    statement = (
        select(Repository)
        .order_by(Repository.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    repositories = list(
        db.scalars(statement).all()
    )

    return {
        "items": repositories,
        "skip": skip,
        "limit": limit,
    }

@router.get(
    "/{repository_id}",
    response_model=RepositoryResponse,
)
def get_repository(
    repository_id: UUID,
    db: Session = Depends(get_db),
):

    repository = db.get(Repository, repository_id)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Repository not found.",
        )

    return repository


@router.delete("/{repository_id}")
def delete_repository(
    repository_id: UUID,
    db: Session = Depends(get_db),
):

    repository = db.get(Repository, repository_id)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Repository not found.",
        )

    db.delete(repository)
    db.commit()

    return {
        "message": "Repository deleted successfully.",
        "repository_id": str(repository_id),
    }