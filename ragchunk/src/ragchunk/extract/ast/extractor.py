"""AST extraction orchestrator."""

from pathlib import Path
from typing import Iterator, Optional

from ragchunk.core.config import ASTConfig
from ragchunk.core.hashing import ast_artifact_id
from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.fallback_parser import FallbackParser, TextOnlyParser
from ragchunk.extract.ast.parser import ParserResult
from ragchunk.extract.ast.registry import ast_extractor_registry
from ragchunk.extract.ast.tree_sitter_parser import create_tree_sitter_parser

# Import CST registry for v2 extractors
try:
    from ragchunk.extract.cst.registry import cst_extractor_registry
except ImportError:
    cst_extractor_registry = None


class ASTExtractor:
    """Orchestrates AST extraction for files."""

    def __init__(self, config: ASTConfig):
        """
        Initialize AST extractor.

        Args:
            config: AST configuration
        """
        self.config = config
        self.tree_sitter_parser = create_tree_sitter_parser() if config.enabled else None
        self.fallback_parser = FallbackParser() if config.fallback_mode == "regex" else None
        self.text_only_parser = TextOnlyParser() if config.fallback_mode == "text_only" else None

    def _get_parser(self):
        """Get appropriate parser based on availability and config."""
        if self.tree_sitter_parser:
            return self.tree_sitter_parser
        elif self.fallback_parser:
            return self.fallback_parser
        elif self.text_only_parser:
            return self.text_only_parser
        else:
            return None

    def _detect_language(self, file_path: str) -> Optional[str]:
        """
        Detect language from file path.

        Args:
            file_path: File path

        Returns:
            Language identifier or None
        """
        ext = Path(file_path).suffix.lower()
        # JavaScript/TypeScript
        if ext in (".js", ".mjs", ".cjs"):
            return "javascript"
        elif ext == ".ts":
            return "typescript"
        elif ext in (".jsx", ".tsx"):
            return "tsx"
        # Python
        elif ext == ".py":
            return "python"
        # PHP
        elif ext == ".php":
            return "php"
        # .NET / C#
        elif ext == ".cs":
            return "c_sharp"
        # Java
        elif ext == ".java":
            return "java"
        # Go
        elif ext == ".go":
            return "go"
        # Rust
        elif ext == ".rs":
            return "rust"
        # Ruby
        elif ext == ".rb":
            return "ruby"
        # Kotlin
        elif ext == ".kt":
            return "kotlin"
        # Swift
        elif ext == ".swift":
            return "swift"
        # Vue
        elif ext == ".vue":
            return "vue"
        # Svelte
        elif ext == ".svelte":
            return "svelte"
        # SQL
        elif ext == ".sql":
            return "sql"
        # Jupyter Notebooks (special handling - JSON structure)
        elif ext == ".ipynb":
            return "jupyter"
        # Config/Schema files
        elif ext == ".proto":
            return "protobuf"
        elif ext in (".tf", ".tfvars"):
            return "hcl"  # Terraform
        elif ext == ".graphql":
            return "graphql"
        return None

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
    ) -> Iterator[Artifact]:
        """
        Extract AST artifacts from a file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content

        Yields:
            Artifact objects
        """
        if not self.config.enabled:
            return

        language = self._detect_language(file_path)
        if not language:
            return

        # Get parser
        parser = self._get_parser()
        if not parser:
            return

        # Parse file
        tree, parser_metadata = parser.parse(content, language)

        # If parse failed and fallback is disabled, return
        if tree is None and self.config.fallback_mode == "disable":
            return

        # Try CST extractors first (v2 - preferred)
        if cst_extractor_registry:
            cst_extractors = cst_extractor_registry.get_for_file(file_path, content)
            for extractor in cst_extractors:
                try:
                    # CST extractors handle their own artifact ID generation
                    for artifact in extractor.extract_from_file(
                        source_ref, file_path, content, parser_metadata
                    ):
                        # Artifact ID should already be set by helper
                        if not artifact.artifact_id:
                            # Fallback ID generation if not set
                            signature = artifact.metadata.get("signature")
                            signature_quality = artifact.metadata.get("signature_quality", "weak")
                            extractor_version = artifact.metadata.get("extractor_version", "2.0.0")
                            
                            if signature and signature_quality == "strong":
                                artifact.artifact_id = ast_artifact_id(
                                    source_ref,
                                    artifact.artifact_path,
                                    artifact.artifact_type,
                                    symbol_signature=signature,
                                    extractor_version=extractor_version,
                                )
                            else:
                                fallback_offset = artifact.metadata.get("start_byte", 0)
                                artifact.artifact_id = ast_artifact_id(
                                    source_ref,
                                    artifact.artifact_path,
                                    artifact.artifact_type,
                                    symbol_signature=None,
                                    extractor_version=extractor_version,
                                    fallback_offset=fallback_offset,
                                )
                        yield artifact
                except Exception:
                    continue

        # Fall back to AST extractors (v1 - legacy)
        extractors = ast_extractor_registry.get_for_file(file_path, content)

        # Extract artifacts from each extractor
        for extractor in extractors:
            try:
                for artifact in extractor.extract_from_file(
                    source_ref, file_path, content, parser_metadata
                ):
                    # Set artifact ID using AST hashing
                    signature = artifact.metadata.get("signature")
                    signature_quality = artifact.metadata.get("signature_quality", "weak")
                    extractor_version = artifact.metadata.get("extractor_version", "1.0.0")

                    if signature and signature_quality == "strong":
                        art_id = ast_artifact_id(
                            source_ref,
                            artifact.artifact_path,
                            artifact.artifact_type,
                            symbol_signature=signature,
                            extractor_version=extractor_version,
                        )
                    else:
                        # Use offset-based fallback
                        fallback_offset = artifact.metadata.get("start_byte", 0)
                        art_id = ast_artifact_id(
                            source_ref,
                            artifact.artifact_path,
                            artifact.artifact_type,
                            symbol_signature=None,
                            extractor_version=extractor_version,
                            fallback_offset=fallback_offset,
                        )

                    artifact.artifact_id = art_id
                    yield artifact

            except Exception:
                # If extractor fails, continue with others
                # In production, might want to log this
                continue

