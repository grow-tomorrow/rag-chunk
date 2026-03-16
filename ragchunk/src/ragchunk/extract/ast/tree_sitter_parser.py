"""Tree-sitter parser implementation."""

from typing import Any, Optional, Tuple

from ragchunk.extract.ast.parser import ASTParser, ParserResult

try:
    import tree_sitter
    from tree_sitter import Language, Parser

    TREE_SITTER_AVAILABLE = True
except ImportError:
    TREE_SITTER_AVAILABLE = False
    Language = None  # type: ignore
    Parser = None  # type: ignore
    tree_sitter = None  # type: ignore

try:
    import tree_sitter_languages

    TREE_SITTER_LANGUAGES_AVAILABLE = True
except ImportError:
    TREE_SITTER_LANGUAGES_AVAILABLE = False
    tree_sitter_languages = None  # type: ignore


class TreeSitterParser(ASTParser):
    """Tree-sitter based AST parser."""

    def __init__(self):
        """Initialize tree-sitter parser."""
        if not TREE_SITTER_AVAILABLE:
            raise ImportError("tree-sitter is not installed. Install with: pip install tree-sitter")

        self.parser = Parser()
        self._languages: dict[str, Language] = {}
        self._grammar_versions: dict[str, str] = {}

        # Try to load languages from tree-sitter-languages
        if TREE_SITTER_LANGUAGES_AVAILABLE:
            self._load_languages()

    def _load_languages(self):
        """Load language grammars from tree-sitter-languages."""
        language_map = {
            "javascript": "javascript",
            "typescript": "typescript",
            "tsx": "tsx",
        }

        for lang_id, lang_name in language_map.items():
            try:
                lang = tree_sitter_languages.get_language(lang_name)
                if lang:
                    self._languages[lang_id] = lang
                    # Try to get version from language object if available
                    self._grammar_versions[lang_id] = getattr(lang, "version", "unknown")
            except Exception:
                # Language not available, skip
                pass

    def parse(self, content: str, language: str) -> Tuple[Optional[Any], dict]:
        """
        Parse content using tree-sitter.

        Args:
            content: Source code content
            language: Language identifier

        Returns:
            Tuple of (AST tree, metadata dict)
        """
        if not self.supports_language(language):
            return None, {
                "parser_kind": "tree-sitter",
                "error": f"Language {language} not supported",
            }

        try:
            lang = self._languages.get(language)
            if not lang:
                return None, {
                    "parser_kind": "tree-sitter",
                    "error": f"Language {language} grammar not loaded",
                }

            self.parser.set_language(lang)
            tree = self.parser.parse(content.encode("utf-8"))

            metadata = {
                "parser_kind": "tree-sitter",
                "grammar_version": self._grammar_versions.get(language, "unknown"),
            }

            # Check for parse errors (tree-sitter handles incomplete code gracefully)
            if tree.root_node.has_error:
                metadata["parse_errors"] = ["Tree has error nodes (incomplete parse)"]

            return tree, metadata

        except Exception as e:
            return None, {
                "parser_kind": "tree-sitter",
                "error": str(e),
                "parse_errors": [str(e)],
            }

    def get_parser_kind(self) -> str:
        """Get parser kind."""
        return "tree-sitter"

    def supports_language(self, language: str) -> bool:
        """Check if language is supported."""
        return language in self._languages


def create_tree_sitter_parser() -> Optional[TreeSitterParser]:
    """
    Create tree-sitter parser if available.

    Returns:
        TreeSitterParser instance or None if not available
    """
    if not TREE_SITTER_AVAILABLE:
        return None

    try:
        return TreeSitterParser()
    except Exception:
        return None

