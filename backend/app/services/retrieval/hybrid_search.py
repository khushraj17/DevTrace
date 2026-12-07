
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.retrieval.vector_search import VectorSearchService
from app.services.retrieval.keyword_search import KeywordSearchService
from app.services.retrieval.rank_fusion import (
    ReciprocalRankFusion,
    FusedSearchResult,
)
from app.services.retrieval.symbol_reranker import SymbolAwareReranker

class HybridSearchService:

    def __init__(
        self,
        semantic_search: VectorSearchService | None = None,
        keyword_search: KeywordSearchService | None = None,
        fusion: ReciprocalRankFusion | None = None,
        reranker: SymbolAwareReranker | None = None,
    ):
        self.semantic_search = semantic_search or VectorSearchService()
        self.keyword_search = keyword_search or KeywordSearchService()
        self.fusion = fusion or ReciprocalRankFusion(k=60)
        self.reranker = reranker or SymbolAwareReranker()

    def search(
        self,
        db: Session,
        repository_id: UUID,
        query: str,
        top_k: int = 5,
        retrieval_k: int = 20,
    ) -> list[FusedSearchResult]:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if not isinstance(top_k, int) or not 1 <= top_k <= 100:
            raise ValueError("top_k must be between 1 and 100.")

        if not isinstance(retrieval_k, int) or not 1 <= retrieval_k <= 100:
            raise ValueError("retrieval_k must be between 1 and 100.")

        # Run semantic retrieval.
        semantic_results = self.semantic_search.search(
            db=db,
            repository_id=repository_id,
            query=query,
            top_k=retrieval_k,
        )

        # Run keyword retrieval.
        keyword_results = self.keyword_search.search(
            db=db,
            repository_id=repository_id,
            query=query,
            top_k=retrieval_k,
        )

        
        # Fuse the full candidate pool, not just the final top_k.
        fused_results = self.fusion.fuse(
            semantic_results=semantic_results,
            keyword_results=keyword_results,
            top_k=retrieval_k,
        )

        # Rerank candidates and return the final results.
        return self.reranker.rerank(
            query=query,
            results=fused_results,
            top_k=top_k,
        )
