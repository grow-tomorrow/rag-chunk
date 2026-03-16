"""Base extractor interface."""

from abc import ABC, abstractmethod
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef


class Extractor(ABC):
    """Base class for source extractors."""

    @abstractmethod
    def extract(self, source_ref: SourceRef) -> Iterator[Artifact]:
        """
        Extract artifacts from a source.

        Args:
            source_ref: Source reference

        Yields:
            Artifact objects
        """
        pass

