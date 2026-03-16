"""Sentence-transformers embedding provider."""

from typing import List, Optional

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None  # type: ignore

from ragchunk.embed.base import EmbeddingProvider


class SentenceTransformersProvider(EmbeddingProvider):
    """Embedding provider using sentence-transformers."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize sentence-transformers provider.

        Args:
            model_name: Model name or path
        """
        if SentenceTransformer is None:
            raise ImportError(
                "sentence-transformers is required. Install with: pip install ragchunk[embed]"
            )

        self.model_name = model_name
        self._model: Optional[SentenceTransformer] = None

    @property
    def model(self) -> SentenceTransformer:
        """Lazy load model."""
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Embed texts using sentence-transformers.

        Args:
            texts: List of text strings

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        embeddings = self.model.encode(texts, convert_to_numpy=False, show_progress_bar=False)
        return [list(emb) for emb in embeddings]

    def model_id(self) -> str:
        """Get model identifier."""
        return f"sentence-transformers:{self.model_name}"

