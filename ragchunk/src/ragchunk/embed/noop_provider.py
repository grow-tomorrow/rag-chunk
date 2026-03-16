"""No-op embedding provider for testing."""

from typing import List

from ragchunk.embed.base import EmbeddingProvider


class NoopEmbeddingProvider(EmbeddingProvider):
    """Deterministic no-op embedding provider for testing."""

    def __init__(self, dimension: int = 384):
        """
        Initialize no-op provider.

        Args:
            dimension: Embedding dimension
        """
        self.dimension = dimension

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Generate deterministic fake embeddings.

        Args:
            texts: List of texts

        Returns:
            List of embedding vectors (deterministic based on text hash)
        """
        import hashlib

        embeddings = []
        for text in texts:
            # Generate deterministic "embedding" based on text hash
            text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
            # Convert hash to floats
            embedding = []
            for i in range(0, min(len(text_hash), self.dimension * 8), 8):
                hex_chunk = text_hash[i : i + 8]
                # Convert hex to float in [0, 1]
                val = int(hex_chunk, 16) / (16**8)
                embedding.append(val)
            # Pad or truncate to dimension
            while len(embedding) < self.dimension:
                embedding.append(0.0)
            embeddings.append(embedding[: self.dimension])

        return embeddings

    def model_id(self) -> str:
        """Get model identifier."""
        return f"noop-{self.dimension}"

