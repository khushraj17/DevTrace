
from dataclasses import dataclass
from uuid import UUID

from app.models.code_chunk import CodeChunk
from app.services.retrieval.vector_search import SearchResult
from app.services.retrieval.keyword_search import KeywordSearchResult


@dataclass
class FusedSearchResult:
    chunk: CodeChunk
    score: float
    semantic_rank: int | None
    keyword_rank: int | None
    fusion_score: float | None = None
    rerank_reasons: list[str] | None = None


class ReciprocalRankFusion:

    def __init__(self, k: int = 60):
        if (
            not isinstance(k, int)
            or isinstance(k, bool)
            or k < 1
        ):
            raise ValueError("RRF k must be a positive integer.")

        self.k = k

    def fuse(
        self,
        semantic_results: list[SearchResult],
        keyword_results: list[KeywordSearchResult],
        top_k: int = 10,
    ) -> list[FusedSearchResult]:

        if (
            not isinstance(top_k, int)
            or isinstance(top_k, bool)
            or not 1 <= top_k <= 100
        ):
            raise ValueError("top_k must be between 1 and 100.")

        fused = {}

        def add_result(chunk, rank, search_type):
            chunk_id = UUID(str(chunk.id))

            if chunk_id not in fused:
                fused[chunk_id] = {
                    "chunk": chunk,
                    "score": 0.0,
                    "semantic_rank": None,
                    "keyword_rank": None,
                }

            fused[chunk_id]["score"] += 1.0 / (self.k + rank)
            fused[chunk_id][f"{search_type}_rank"] = rank

        # Semantic rankings
        for rank, result in enumerate(semantic_results, start=1):
            add_result(result.chunk, rank, "semantic")

        # Keyword rankings
        for result in keyword_results:
            add_result(result.chunk, result.rank, "keyword")

        # Preserve the original fusion score
        ranked_results = [
            FusedSearchResult(
                chunk=item["chunk"],
                score=item["score"],
                semantic_rank=item["semantic_rank"],
                keyword_rank=item["keyword_rank"],
                fusion_score=item["score"],
            )
            for item in fused.values()
        ]

        ranked_results.sort(
            key=lambda result: result.score,
            reverse=True,
        )

        # Identify symbols with an implementation
        implemented_symbols = {
            (result.chunk.file_path, result.chunk.qualified_name)
            for result in ranked_results
            if "@overload" not in result.chunk.content
        }

        # Remove overload declarations when implementation exists
        filtered_results = [
            result
            for result in ranked_results
            if not (
                "@overload" in result.chunk.content
                and (
                    result.chunk.file_path,
                    result.chunk.qualified_name,
                ) in implemented_symbols
            )
        ]

        return filtered_results[:top_k]
