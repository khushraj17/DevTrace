
import os
import time
import httpx
import numpy as np


class EmbeddingService:
    MODEL_NAME = "jina-embeddings-v2-base-code"
    DIMENSION = 768
    API_URL = "https://api.jina.ai/v1/embeddings"
    BATCH_SIZE = 8

    def __init__(self):
        self.api_key = os.getenv("JINA_API_KEY")

        if not self.api_key:
            raise ValueError("JINA_API_KEY is not configured.")


    def _embed_batch(self, texts: list[str]) -> np.ndarray:
        max_retries = 5

        for attempt in range(max_retries):
            try:
                response = httpx.post(
                    self.API_URL,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.MODEL_NAME,
                        "input": texts,
                        "normalized": True,
                        "embedding_type": "float",
                    },
                    timeout=httpx.Timeout(
                        connect=15.0,
                        read=120.0,
                        write=30.0,
                        pool=15.0,
                    ),
                )

                # Retry only temporary server/rate-limit errors.
                if response.status_code in (429, 500, 502, 503, 504):
                    if attempt == max_retries - 1:
                        response.raise_for_status()

                    retry_after = response.headers.get("Retry-After")
                    delay = (
                        float(retry_after)
                        if retry_after and retry_after.isdigit()
                        else 2 ** attempt
                    )

                    time.sleep(delay)
                    continue

                response.raise_for_status()

                data = response.json()["data"]
                data.sort(key=lambda item: item["index"])

                vectors = [
                    item["embedding"]
                    for item in data
                ]

                result = np.asarray(vectors, dtype=np.float32)

                if result.shape != (len(texts), self.DIMENSION):
                    raise ValueError(
                        f"Expected shape ({len(texts)}, {self.DIMENSION}), "
                        f"received {result.shape}"
                    )

                return result

            except (httpx.TimeoutException, httpx.TransportError):
                if attempt == max_retries - 1:
                    raise

                delay = 2 ** attempt
                time.sleep(delay)

        raise RuntimeError("Embedding request failed after retries.")


    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, self.DIMENSION), dtype=np.float32)

        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("All input texts must be non-empty strings.")

        batches = []

        for start in range(0, len(texts), self.BATCH_SIZE):
            batch = texts[start:start + self.BATCH_SIZE]
            batches.append(self._embed_batch(batch))

        return np.concatenate(batches, axis=0)

    def embed_query(self, query: str) -> np.ndarray:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        return self._embed_batch([query])[0]
