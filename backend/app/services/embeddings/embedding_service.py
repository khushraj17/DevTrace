
import threading

import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingService:

    MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
    DIMENSION = 384

    def __init__(self, device="cpu"):
        self.device = device
        self._model = None
        self._lock = threading.Lock()

    @property
    def model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    self._model = SentenceTransformer(
                        self.MODEL_NAME,
                        device=self.device
                    )

        return self._model

    @property
    def dimension(self):
        return self.DIMENSION

    def embed_documents(self, texts: list[str]) -> np.ndarray:

        if not texts:
            return np.empty(
                (0, self.dimension),
                dtype=np.float32
            )

        if any(not isinstance(t, str) or not t.strip() for t in texts):
            raise ValueError("Embedding text cannot be empty.")

        embeddings = self.model.encode(
            texts,
            batch_size=4,
            show_progress_bar=False,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

        return np.asarray(embeddings, dtype=np.float32)

    def embed_query(self, query: str) -> np.ndarray:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        embedding = self.model.encode(
            query.strip(),
            batch_size=1,
            show_progress_bar=False,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

        return np.asarray(embedding, dtype=np.float32)
