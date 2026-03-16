"""Parser abstraction for AST extraction."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple


class ASTParser(ABC):
    """Abstract AST parser interface."""

    @abstractmethod
    def parse(self, content: str, language: str) -> Tuple[Optional[Any], Dict[str, Any]]:
        """
        Parse content into AST.

        Args:
            content: Source code content
            language: Language identifier ('javascript', 'typescript', 'tsx')

        Returns:
            Tuple of (AST tree or None, metadata dict)
            Metadata should include: parser_kind, grammar_version, errors
        """
        pass

    @abstractmethod
    def get_parser_kind(self) -> str:
        """
        Get parser kind identifier.

        Returns:
            Parser kind string (e.g., 'tree-sitter', 'fallback', 'text')
        """
        pass

    @abstractmethod
    def supports_language(self, language: str) -> bool:
        """
        Check if parser supports a language.

        Args:
            language: Language identifier

        Returns:
            True if language is supported
        """
        pass


class ParserResult:
    """Result of parsing operation."""

    def __init__(
        self,
        tree: Optional[Any],
        parser_kind: str,
        grammar_version: Optional[str] = None,
        errors: Optional[list] = None,
        fallback_reason: Optional[str] = None,
    ):
        """
        Initialize parser result.

        Args:
            tree: Parsed AST tree (or None if parse failed)
            parser_kind: Kind of parser used
            grammar_version: Grammar version (if applicable)
            errors: List of parse errors (if any)
            fallback_reason: Reason for fallback (if applicable)
        """
        self.tree = tree
        self.parser_kind = parser_kind
        self.grammar_version = grammar_version
        self.errors = errors or []
        self.fallback_reason = fallback_reason

    def to_metadata(self) -> Dict[str, Any]:
        """Convert to metadata dict for artifacts."""
        metadata = {
            "parser_kind": self.parser_kind,
        }
        if self.grammar_version:
            metadata["grammar_version"] = self.grammar_version
        if self.errors:
            metadata["parse_errors"] = self.errors
        if self.fallback_reason:
            metadata["fallback_reason"] = self.fallback_reason
        return metadata

