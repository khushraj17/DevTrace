from functools import lru_cache
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.repository import Repository

from app.schemas.chat import ChatResponse
from app.schemas.llm import LLMUsage

from app.services.embeddings.embedding_service import EmbeddingService
from app.services.retrieval.vector_search import VectorSearchService
from app.services.retrieval.keyword_search import KeywordSearchService
from app.services.retrieval.rank_fusion import ReciprocalRankFusion
from app.services.retrieval.context_builder import ContextBuilder
from app.services.llm.llm_service import LLMService, LLMServiceError
from app.services.embeddings.dependencies import get_embedding_service



class RAGService:

    def __init__(self,embedding_service=None):
        self.embedding_service = (
            embedding_service or get_embedding_service()
        )

        self.vector_search = VectorSearchService(
            embedding_service= self.embedding_service
        )

        self.keyword_search = KeywordSearchService()
        self.fusion = ReciprocalRankFusion(k=60)
        self.context_builder = ContextBuilder(
            max_context_chars=12000
        )
        self.llm_service = LLMService()

    def ask(
        self,
        db: Session,
        repository: Repository,
        question: str,
    ) -> ChatResponse:

        repository_id = repository.id

        # 1. Semantic retrieval
        semantic_results = self.vector_search.search(
            db=db,
            repository_id=repository_id,
            query=question,
            top_k=10,
        )

        # 2. Keyword retrieval
        keyword_results = self.keyword_search.search(
            db=db,
            repository_id=repository_id,
            query=question,
            top_k=20,
        )

        # 3. Combine retrieval rankings
        fused_results = self.fusion.fuse(
            semantic_results=semantic_results,
            keyword_results=keyword_results,
            top_k=10,
        )

        # 4. Handle empty retrieval
        if not fused_results:
            return ChatResponse(
                answer=(
                    "I couldn't find relevant code in this repository "
                    "to answer your question."
                ),
                citations=[],
                insufficient_evidence=True,
                model=None,
                usage=None,
            )

        # 5. Build repository context
        try:
            built_context = self.context_builder.build(
                fused_results
            )
        except ValueError:
            return ChatResponse(
                answer=(
                    "I couldn't construct sufficient repository context "
                    "to answer your question."
                ),
                citations=[],
                insufficient_evidence=True,
                model=None,
                usage=None,
            )

        # 6. Generate structured LLM answer
        llm_result = self.llm_service.generate(
            question=question,
            context=built_context.context,
            allowed_source_ids=built_context.allowed_source_ids,
        )

        # 7. Map source IDs back to citation metadata
        source_map = {
            source.source_id: source
            for source in built_context.sources
        }

        citations = [
            source_map[source_id]
            for source_id in llm_result.answer.citations
        ]

        # 8. Return final response
        return ChatResponse(
            answer=llm_result.answer.answer,
            citations=citations,
            insufficient_evidence=(
                llm_result.answer.insufficient_evidence
            ),
            model=llm_result.model,
            usage=llm_result.usage,
        )


@lru_cache(maxsize=1)
def get_rag_service() -> RAGService:
    """
    Lazily initialize and reuse the RAG service.

    This avoids loading the embedding model for every request.
    """
    return RAGService()