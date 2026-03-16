"""Filesystem extractor with ignore rules."""

import os
from pathlib import Path
from typing import Iterator, List, Optional

from ragchunk.core.config import ASTConfig, IgnoreConfig, RagchunkConfig
from ragchunk.core.hashing import artifact_id
from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.extractor import ASTExtractor

from .base import Extractor


class FilesystemExtractor(Extractor):
    """Extract artifacts from filesystem."""

    def __init__(
        self,
        ignore_config: Optional[IgnoreConfig] = None,
        ast_config: Optional[ASTConfig] = None,
    ):
        """
        Initialize filesystem extractor.

        Args:
            ignore_config: Ignore configuration (uses defaults if None)
            ast_config: AST extraction configuration (uses defaults if None)
        """
        self.ignore_config = ignore_config or IgnoreConfig()
        self.ast_config = ast_config or ASTConfig()
        self.ast_extractor = ASTExtractor(self.ast_config) if self.ast_config.enabled else None

    def _should_ignore(self, file_path: Path) -> bool:
        """
        Check if a file should be ignored.

        Args:
            file_path: Path to check

        Returns:
            True if file should be ignored
        """
        # Check extension
        if file_path.suffix.lower() in [ext.lower() for ext in self.ignore_config.extensions]:
            return True

        # Check glob patterns
        file_str = str(file_path)
        for glob_pattern in self.ignore_config.globs:
            if self._matches_glob(file_str, glob_pattern):
                return True

        # Check file size
        try:
            if file_path.stat().st_size > self.ignore_config.max_bytes:
                return True
        except (OSError, ValueError):
            return True  # Ignore files we can't stat

        return False

    def _matches_glob(self, path: str, pattern: str) -> bool:
        """
        Simple glob matching (supports **).

        Args:
            path: Path to match
            pattern: Glob pattern

        Returns:
            True if path matches pattern
        """
        import fnmatch

        # Convert ** pattern to fnmatch pattern
        pattern = pattern.replace("**/", "").replace("/**", "")
        return fnmatch.fnmatch(path, pattern) or pattern in path

    def _read_file_safe(self, file_path: Path) -> Optional[str]:
        """
        Read file with error handling.

        Args:
            file_path: Path to file

        Returns:
            File content or None if unreadable
        """
        try:
            # Try UTF-8 first
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            # Fallback: replace errors
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    return f.read()
            except Exception:
                return None
        except Exception:
            return None

    def extract(self, source_ref: SourceRef) -> Iterator[Artifact]:
        """
        Extract artifacts from filesystem.

        Args:
            source_ref: Source reference with path to directory

        Yields:
            Artifact objects (both text and AST artifacts)
        """
        source_path = Path(source_ref.path)
        if not source_path.exists():
            return

        if source_path.is_file():
            # Single file
            if not self._should_ignore(source_path):
                content = self._read_file_safe(source_path)
                if content is not None:
                    yield from self._extract_from_file(source_ref, source_path, content, source_path)
        else:
            # Directory
            for root, dirs, files in os.walk(source_path):
                # Filter dirs to skip ignored paths
                dirs[:] = [d for d in dirs if not self._should_ignore(Path(root) / d)]

                for file in files:
                    file_path = Path(root) / file
                    if not self._should_ignore(file_path):
                        content = self._read_file_safe(file_path)
                        if content is not None:
                            rel_path = file_path.relative_to(source_path)
                            yield from self._extract_from_file(source_ref, file_path, content, rel_path)

    def _extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: Path,
        content: str,
        artifact_path,
    ) -> Iterator[Artifact]:
        """
        Extract artifacts from a single file (text + AST).

        Args:
            source_ref: Source reference
            file_path: Full file path
            content: File content
            artifact_path: Path for artifact (relative or absolute)

        Yields:
            Artifact objects
        """
        # Extract AST artifacts if enabled
        ast_artifacts = []
        if self.ast_extractor:
            try:
                ast_artifacts = list(
                    self.ast_extractor.extract_from_file(
                        source_ref, str(artifact_path), content
                    )
                )
            except Exception:
                # AST extraction failed, continue with text extraction
                pass

        # Determine what to yield based on priority
        if self.ast_config.artifact_priority == "ast_only" and ast_artifacts:
            # Only yield AST artifacts
            yield from ast_artifacts
        elif self.ast_config.artifact_priority == "text_only":
            # Only yield text artifact
            art_id = artifact_id(source_ref, str(artifact_path), "file")
            yield Artifact(
                artifact_id=art_id,
                source_ref=source_ref,
                artifact_path=str(artifact_path),
                artifact_type="file",
                content=content,
            )
        else:
            # Yield both (default)
            # Yield text artifact
            art_id = artifact_id(source_ref, str(artifact_path), "file")
            yield Artifact(
                artifact_id=art_id,
                source_ref=source_ref,
                artifact_path=str(artifact_path),
                artifact_type="file",
                content=content,
            )
            # Yield AST artifacts
            yield from ast_artifacts

