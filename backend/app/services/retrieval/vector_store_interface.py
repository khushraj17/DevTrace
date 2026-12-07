
from abc import ABC, abstractmethod
import numpy as np

from app.services.chunking.code_chunker import CodeChunk
from app.services.retrieval.vector_store import SearchResult


class VectorStoreInterface(ABC):

    @abstractmethod
    def add(
        self,
        chunks: list[CodeChunk],
        embeddings: np.ndarray
    ) -> None:
        pass

    @abstractmethod
    def search(
        self,
        query_embedding: np.ndarray,
        repository_id: str,
        top_k: int = 5
    ) -> list[SearchResult]:
        pass
