from functools import lru_cache

from app.services.ingestion.ingestion_service import IngestionService
from app.services.embeddings.dependencies import get_embedding_service


@lru_cache(maxsize=1)
def get_ingestion_service() -> IngestionService:
    return IngestionService(
        embedding_service=get_embedding_service()
    )