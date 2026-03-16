"""Svelte component extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class SvelteExtractor(ASTArtifactExtractor):
    """Extract Svelte components."""

    def __init__(self):
        """Initialize Svelte extractor."""

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: dict,
    ) -> Iterator[Artifact]:
        """
        Extract Svelte component from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact object for component
        """
        # Extract script section
        script_match = re.search(r"<script[^>]*>([\s\S]*?)</script>", content)
        if script_match:
            script_content = script_match.group(1)
            start_pos = script_match.start()
            end_pos = script_match.end()

            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = "svelte_component"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="svelte_component",
                content=script_content,
                metadata={
                    **parser_metadata,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_byte": start_pos,
                    "end_byte": end_pos,
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["svelte_component"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file is a Svelte component."""
        if not file_path.endswith(".svelte"):
            return False

        return "<script" in content

