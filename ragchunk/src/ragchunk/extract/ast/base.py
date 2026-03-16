"""Base AST artifact extractor interface."""

from abc import ABC, abstractmethod
from typing import Iterator, Optional

from ragchunk.core.types import Artifact, SourceRef


class ASTArtifactExtractor(ABC):
    """Base class for AST-based semantic artifact extractors."""

    @abstractmethod
    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: dict,
    ) -> Iterator[Artifact]:
        """
        Extract semantic artifacts from a file using AST.

        Args:
            source_ref: Source reference
            file_path: Path to file within source
            content: File content as string
            parser_metadata: Parser metadata (parser_kind, grammar_version, etc.)

        Yields:
            Artifact objects with semantic type and metadata
        """
        pass

    @abstractmethod
    def get_artifact_types(self) -> list[str]:
        """
        Get list of artifact types this extractor produces.

        Returns:
            List of artifact type strings
        """
        pass

    @abstractmethod
    def get_extractor_version(self) -> str:
        """
        Get extractor version for determinism.

        Returns:
            Version string
        """
        pass

    @abstractmethod
    def supports_file(self, file_path: str, content: str) -> bool:
        """
        Check if this extractor supports the given file.

        Args:
            file_path: File path
            content: File content

        Returns:
            True if extractor can process this file
        """
        pass

