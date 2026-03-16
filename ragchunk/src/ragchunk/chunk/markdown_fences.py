"""Markdown chunker with code fence atomicity."""

from typing import Iterator

from ragchunk.core.config import ChunkerConfig
from ragchunk.core.types import Artifact, Chunk
from ragchunk.extract.parsers.markdown import find_code_fences

from .base import Chunker
from .token_budget import TokenBudgetChunker


class MarkdownFenceChunker(Chunker):
    """Chunker that preserves markdown code fences as atomic units."""

    def __init__(self, config: ChunkerConfig):
        """
        Initialize markdown fence chunker.

        Args:
            config: Chunker configuration
        """
        self.config = config
        self.base_chunker = TokenBudgetChunker(config)

    def chunk(self, artifact: Artifact) -> Iterator[Chunk]:
        """
        Chunk artifact preserving code fences.

        Args:
            artifact: Artifact to chunk

        Yields:
            Chunk objects
        """
        if not self.config.preserve_markdown_fences:
            # Fall back to base chunker
            yield from self.base_chunker.chunk(artifact)
            return

        content = artifact.content
        fences = find_code_fences(content)

        if not fences:
            # No fences, use base chunker
            yield from self.base_chunker.chunk(artifact)
            return

        # Split content into segments (text + fence pairs)
        segments = self._split_by_fences(content, fences)

        # Chunk each segment, preserving fence boundaries
        current_offset = 0
        for segment_text, is_fence in segments:
            if is_fence:
                # Fence is atomic - yield as single chunk if not too large
                if self._should_split_fence(segment_text):
                    # Split oversized fence using base chunker
                    temp_artifact = Artifact(
                        artifact_id=artifact.artifact_id,
                        source_ref=artifact.source_ref,
                        artifact_path=artifact.artifact_path,
                        artifact_type=artifact.artifact_type,
                        content=segment_text,
                    )
                    for chunk in self.base_chunker.chunk(temp_artifact):
                        # Adjust offsets
                        yield Chunk(
                            artifact_id=artifact.artifact_id,
                            start_offset=current_offset + chunk.start_offset,
                            end_offset=current_offset + chunk.end_offset,
                            text=chunk.text,
                            metadata={**chunk.metadata, "is_code_fence": True},
                        )
                else:
                    # Atomic fence chunk
                    yield Chunk(
                        artifact_id=artifact.artifact_id,
                        start_offset=current_offset,
                        end_offset=current_offset + len(segment_text),
                        text=segment_text,
                        metadata={"is_code_fence": True, "chunker": "markdown_fence"},
                    )
            else:
                # Regular text - use base chunker
                temp_artifact = Artifact(
                    artifact_id=artifact.artifact_id,
                    source_ref=artifact.source_ref,
                    artifact_path=artifact.artifact_path,
                    artifact_type=artifact.artifact_type,
                    content=segment_text,
                )
                for chunk in self.base_chunker.chunk(temp_artifact):
                    yield Chunk(
                        artifact_id=artifact.artifact_id,
                        start_offset=current_offset + chunk.start_offset,
                        end_offset=current_offset + chunk.end_offset,
                        text=chunk.text,
                        metadata=chunk.metadata,
                    )

            current_offset += len(segment_text)

    def _split_by_fences(self, content: str, fences: list[tuple[int, int, str]]) -> list[tuple[str, bool]]:
        """
        Split content into segments (text/fence).

        Args:
            content: Full content
            fences: List of (start, end, lang) fence tuples

        Returns:
            List of (text, is_fence) tuples
        """
        segments = []
        last_end = 0

        for fence_start, fence_end, _lang in fences:
            # Text before fence
            if fence_start > last_end:
                segments.append((content[last_end:fence_start], False))

            # Fence itself
            segments.append((content[fence_start:fence_end], True))
            last_end = fence_end

        # Remaining text
        if last_end < len(content):
            segments.append((content[last_end:], False))

        return segments

    def _should_split_fence(self, fence_text: str) -> bool:
        """
        Check if fence is too large and should be split.

        Args:
            fence_text: Fence content

        Returns:
            True if fence should be split
        """
        import tiktoken

        encoding = tiktoken.get_encoding("cl100k_base")
        tokens = encoding.encode(fence_text)
        return len(tokens) > self.config.token_budget * 2  # Allow 2x budget for fences

