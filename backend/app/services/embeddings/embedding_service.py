
import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingService:

    MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

    def __init__(self, device=None):

        # Load the pretrained embedding model.
        self.model = SentenceTransformer(
            self.MODEL_NAME,
            device=device
        )

        # Get vector dimensions from the model itself.
        self.dimension = self.model.get_sentence_embedding_dimension()

    def embed_documents(self, texts: list[str]) -> np.ndarray:

        if not texts:
            return np.empty(
                (0, self.dimension),
                dtype=np.float32
            )

        if any(not text.strip() for text in texts):
            raise ValueError("Embedding text cannot be empty.")

        embeddings = self.model.encode(
            texts,
            batch_size=16,
            show_progress_bar=True,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

        return np.asarray(embeddings, dtype=np.float32)

    
    def embed_query(self, query: str) -> np.ndarray:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        embedding = self.model.encode(
            query.strip(),
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

        return np.asarray(embedding, dtype=np.float32)
