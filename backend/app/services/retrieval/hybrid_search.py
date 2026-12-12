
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

    MAX_TOP_K = 100
    MAX_RETRIEVAL_K = 20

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

        # 1. Validate query
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        # 2. Validate final result count
        if (
            not isinstance(top_k, int)
            or isinstance(top_k, bool)
            or not 1 <= top_k <= self.MAX_TOP_K
        ):
            raise ValueError("top_k must be between 1 and 100.")

        # 3. Validate candidate retrieval count
        if (
            not isinstance(retrieval_k, int)
            or isinstance(retrieval_k, bool)
            or not 1 <= retrieval_k <= self.MAX_RETRIEVAL_K
        ):
            raise ValueError("retrieval_k must be between 1 and 20.")

        if top_k > retrieval_k:
            raise ValueError("top_k cannot exceed retrieval_k.")

        # 4. Semantic retrieval
        semantic_results = self.semantic_search.search(
            db=db,
            repository_id=repository_id,
            query=query.strip(),
            top_k=retrieval_k,
        )

        # 5. Keyword retrieval
        keyword_results = self.keyword_search.search(
            db=db,
            repository_id=repository_id,
            query=query.strip(),
            top_k=retrieval_k,
        )

        # 6. Reciprocal Rank Fusion
        fused_results = self.fusion.fuse(
            semantic_results=semantic_results,
            keyword_results=keyword_results,
            top_k=retrieval_k,
        )

        # 7. Symbol-aware reranking
        return self.reranker.rerank(
            query=query.strip(),
            results=fused_results,
            top_k=top_k,
        )
