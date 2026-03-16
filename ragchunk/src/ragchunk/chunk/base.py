"""Base chunker interface."""

from abc import ABC, abstractmethod
from typing import Iterator

from ragchunk.core.types import Artifact, Chunk


class Chunker(ABC):
    """Base class for chunking strategies."""

    @abstractmethod
    def chunk(self, artifact: Artifact) -> Iterator[Chunk]:
        """
        Chunk an artifact into smaller pieces.

        Args:
            artifact: Artifact to chunk

        Yields:
            Chunk objects
        """
        pass

