"""AST-aware chunking that preserves semantic boundaries."""

from typing import Iterator, Optional

from ragchunk.core.config import ChunkerConfig
from ragchunk.core.types import Artifact, Chunk

from .base import Chunker
from .token_budget import TokenBudgetChunker


class ASTAwareChunker(Chunker):
    """Chunker that respects AST artifact boundaries."""

    def __init__(self, config: ChunkerConfig, base_chunker: Optional[Chunker] = None):
        """
        Initialize AST-aware chunker.

        Args:
            config: Chunker configuration
            base_chunker: Base chunker to use for fallback (defaults to TokenBudgetChunker)
        """
        self.config = config
        self.base_chunker = base_chunker or TokenBudgetChunker(config)

    def chunk(self, artifact: Artifact) -> Iterator[Chunk]:
        """
        Chunk artifact respecting AST boundaries.

        Args:
            artifact: Artifact to chunk

        Yields:
            Chunk objects
        """
        # Check if this is an AST artifact
        artifact_type = artifact.artifact_type
        is_ast_artifact = artifact_type not in ("file", "text")

        if not is_ast_artifact:
            # Regular artifact, use base chunker
            yield from self.base_chunker.chunk(artifact)
            return

        # AST artifacts should be atomic by default
        # Check if oversized and needs splitting
        import tiktoken

        encoding = tiktoken.get_encoding("cl100k_base")
        tokens = encoding.encode(artifact.content)

        if len(tokens) <= self.config.token_budget:
            # Atomic chunk
            start_byte = artifact.metadata.get("start_byte", 0)
            end_byte = artifact.metadata.get("end_byte", len(artifact.content))
            start_line = artifact.metadata.get("start_line", 1)
            end_line = artifact.metadata.get("end_line", 1)

            yield Chunk(
                artifact_id=artifact.artifact_id,
                start_offset=start_byte,
                end_offset=end_byte,
                text=artifact.content,
                metadata={
                    **artifact.metadata,
                    "chunker": "ast_aware",
                    "atomic": True,
                },
            )
        else:
            # Oversized, try to split by AST boundaries
            # For now, fallback to base chunker
            # In future, could implement AST-aware splitting
            yield from self.base_chunker.chunk(artifact)

