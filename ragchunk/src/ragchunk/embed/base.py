"""Base embedding provider interface."""

from abc import ABC, abstractmethod
from typing import List


class EmbeddingProvider(ABC):
    """Base class for embedding providers."""

    @abstractmethod
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Embed a list of texts.

        Args:
            texts: List of text strings

        Returns:
            List of embedding vectors (list of floats)
        """
        pass

    @abstractmethod
    def model_id(self) -> str:
        """
        Get model identifier for determinism.

        Returns:
            Model identifier string
        """
        pass

