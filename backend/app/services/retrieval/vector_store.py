
import numpy as np
from dataclasses import dataclass

from app.services.chunking.code_chunker import CodeChunk


@dataclass
class SearchResult:
    chunk: CodeChunk
    score: float


class VectorStore:

    def __init__(self, dimension: int = 384):
        self.dimension = dimension

        self.chunks: list[CodeChunk] = []
        self.vectors: np.ndarray | None = None

    def _normalize(self, vectors: np.ndarray) -> np.ndarray:

        norms = np.linalg.norm(vectors, axis=1, keepdims=True)

        if np.any(norms == 0):
            raise ValueError("Zero-length embedding detected.")

        return vectors / norms

    def add(
        self,
        chunks: list[CodeChunk],
        embeddings: np.ndarray,
    ) -> None:

        embeddings = np.asarray(embeddings, dtype=np.float32)

        if len(chunks) != len(embeddings):
            raise ValueError("Chunks and embeddings count mismatch.")

        if embeddings.ndim != 2:
            raise ValueError("Embeddings must be a 2D array.")

        if embeddings.shape[1] != self.dimension:
            raise ValueError("Embedding dimension mismatch.")

        if not np.all(np.isfinite(embeddings)):
            raise ValueError("Invalid embedding values.")

        if not chunks:
            return

        embeddings = self._normalize(embeddings)

        if self.vectors is None:
            self.vectors = embeddings
        else:
            self.vectors = np.vstack(
                [self.vectors, embeddings]
            )

        self.chunks.extend(chunks)

    def search(
        self,
        query_embedding: np.ndarray,
        repository_id: str,
        top_k: int = 5,
    ) -> list[SearchResult]:

        if not repository_id:
            raise ValueError("repository_id is required.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        if self.vectors is None or not self.chunks:
            return []

        query_embedding = np.asarray(
            query_embedding,
            dtype=np.float32,
        ).reshape(1, -1)

        if query_embedding.shape[1] != self.dimension:
            raise ValueError("Query dimension mismatch.")

        query_embedding = self._normalize(query_embedding)

        # Identify chunks belonging to the requested repository.
        matching_indices = [
            index
            for index, chunk in enumerate(self.chunks)
            if chunk.repository_id == repository_id
        ]

        if not matching_indices:
            return []

        # Retrieve only the selected repository's vectors.
        candidate_vectors = self.vectors[matching_indices]

        # Calculate similarity within the filtered repository.
        scores = (candidate_vectors @ query_embedding.T).flatten()

        # Select the highest-scoring results.
        top_positions = np.argsort(scores)[::-1][:top_k]

        results = []

        for position in top_positions:

            original_index = matching_indices[position]

            results.append(
                SearchResult(
                    chunk=self.chunks[original_index],
                    score=float(scores[position]),
                )
            )

        return results
