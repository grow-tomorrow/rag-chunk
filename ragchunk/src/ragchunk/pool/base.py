"""Base pooling interface."""

from abc import ABC, abstractmethod
from typing import List

from ragchunk.core.types import Record


class PoolingStrategy(ABC):
    """Base class for pooling strategies."""

    @abstractmethod
    def pool(self, chunk_records: List[Record]) -> Record:
        """
        Pool chunk records into an artifact record.

        Args:
            chunk_records: List of chunk records with embeddings

        Returns:
            Artifact record with pooled embedding
        """
        pass

