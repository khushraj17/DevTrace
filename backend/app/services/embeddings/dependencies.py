from functools import lru_cache

from app.services.embeddings.embedding_service import EmbeddingService


@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService(device="cpu")