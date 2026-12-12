
from dataclasses import dataclass
from math import isfinite, sqrt
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.code_chunk import CodeChunk
from app.services.embeddings.embedding_service import EmbeddingService


@dataclass
class SearchResult:
    chunk: CodeChunk
    score: float


class VectorSearchService:

    MAX_TOP_K = 20

    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
    ):
        self.embedding_service = (
            embedding_service or EmbeddingService()
        )

    def search(
        self,
        db: Session,
        repository_id: UUID,
        query: str,
        top_k: int = 5,
    ) -> list[SearchResult]:

        # 1. Validate input
        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if not isinstance(top_k, int) or isinstance(top_k, bool):
            raise ValueError("top_k must be an integer.")

        if not 1 <= top_k <= self.MAX_TOP_K:
            raise ValueError(
                f"top_k must be between 1 and {self.MAX_TOP_K}."
            )

        # 2. Generate query embedding
        query_vector = self.embedding_service.embed_query(
            query.strip()
        )

        # 3. Validate embedding
        if len(query_vector.shape) != 1:
            raise ValueError("Query embedding must be one-dimensional.")

        if query_vector.shape[0] != self.embedding_service.DIMENSION:
            raise ValueError("Query embedding dimension mismatch.")

        if not all(isfinite(float(value)) for value in query_vector):
            raise ValueError("Query embedding contains invalid values.")

        norm = sqrt(sum(float(value) ** 2 for value in query_vector))

        if norm == 0:
            raise ValueError("Query embedding cannot be a zero vector.")

        # 4. Calculate cosine distance in PostgreSQL
        distance = CodeChunk.embedding.cosine_distance(
            query_vector.tolist()
        ).label("cosine_distance")

        # 5. Search only inside the requested repository
        statement = (
            select(CodeChunk, distance)
            .where(
                CodeChunk.repository_id == repository_id,
                CodeChunk.embedding.is_not(None),
            )
            .order_by(distance)
            .limit(top_k)
        )

        if not isinstance(repository_id, UUID):
            raise ValueError("repository_id must be a UUID.")

        # 6. Execute query
        rows = db.execute(statement).all()

        # 7. Convert distance into similarity score
        results = []

        for chunk, cosine_distance in rows:
            score = 1.0 - float(cosine_distance)

            if not isfinite(score):
                raise ValueError("Invalid cosine similarity score.")
            results.append(
                SearchResult(
                    chunk=chunk,
                    score=score,
                )
            )

        return results
