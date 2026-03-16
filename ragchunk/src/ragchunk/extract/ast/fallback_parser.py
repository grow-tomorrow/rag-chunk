"""Fallback parser using regex patterns."""

import re
from typing import Any, Optional, Tuple

from ragchunk.extract.ast.parser import ASTParser


class FallbackParser(ASTParser):
    """Simple regex-based fallback parser for common patterns."""

    def __init__(self):
        """Initialize fallback parser."""
        # Common patterns for JS/TS
        self.patterns = {
            "function": re.compile(
                r"(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\([^)]*\)\s*\{",
                re.MULTILINE,
            ),
            "arrow_function": re.compile(
                r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\([^)]*\)\s*=>",
                re.MULTILINE,
            ),
            "class": re.compile(r"(?:export\s+)?class\s+(\w+)", re.MULTILINE),
            "component": re.compile(
                r"(?:export\s+)?(?:const|function)\s+(\w+)\s*[:=]\s*(?:\([^)]*\)\s*=>|function)",
                re.MULTILINE,
            ),
        }

    def parse(self, content: str, language: str) -> Tuple[Optional[Any], dict]:
        """
        Parse content using regex patterns.

        Args:
            content: Source code content
            language: Language identifier

        Returns:
            Tuple of (None for AST, metadata dict with found patterns)
        """
        if not self.supports_language(language):
            return None, {
                "parser_kind": "fallback",
                "error": f"Language {language} not supported",
            }

        # Extract basic patterns
        found_patterns = {}
        for pattern_name, pattern in self.patterns.items():
            matches = pattern.findall(content)
            if matches:
                found_patterns[pattern_name] = matches

        metadata = {
            "parser_kind": "fallback",
            "found_patterns": found_patterns,
        }

        return None, metadata

    def get_parser_kind(self) -> str:
        """Get parser kind."""
        return "fallback"

    def supports_language(self, language: str) -> bool:
        """Check if language is supported."""
        return language in ["javascript", "typescript", "tsx"]


class TextOnlyParser(ASTParser):
    """Parser that indicates text-only extraction (no AST)."""

    def parse(self, content: str, language: str) -> Tuple[Optional[Any], dict]:
        """
        Return None to indicate text-only extraction.

        Args:
            content: Source code content
            language: Language identifier

        Returns:
            Tuple of (None, metadata dict)
        """
        return None, {
            "parser_kind": "text",
            "fallback_reason": "AST extraction disabled or parser unavailable",
        }

    def get_parser_kind(self) -> str:
        """Get parser kind."""
        return "text"

    def supports_language(self, language: str) -> bool:
        """Supports all languages (but returns None for AST)."""
        return True

