"""JSON chunker with structural preservation."""

import json
from typing import Any, Iterator

from ragchunk.core.config import ChunkerConfig
from ragchunk.core.types import Artifact, Chunk
from ragchunk.extract.parsers.json import is_valid_json

from .base import Chunker
from .token_budget import TokenBudgetChunker


class JsonAtomicChunker(Chunker):
    """Chunker that preserves JSON structure."""

    def __init__(self, config: ChunkerConfig):
        """
        Initialize JSON atomic chunker.

        Args:
            config: Chunker configuration
        """
        self.config = config
        self.base_chunker = TokenBudgetChunker(config)

    def chunk(self, artifact: Artifact) -> Iterator[Chunk]:
        """
        Chunk artifact preserving JSON structure.

        Args:
            artifact: Artifact to chunk

        Yields:
            Chunk objects
        """
        if not self.config.preserve_json_structure:
            # Fall back to base chunker
            yield from self.base_chunker.chunk(artifact)
            return

        content = artifact.content
        if not is_valid_json(content):
            # Not valid JSON, use base chunker
            yield from self.base_chunker.chunk(artifact)
            return

        try:
            data = json.loads(content)
            # Chunk JSON preserving structure
            yield from self._chunk_json_structure(artifact, data, content)
        except (json.JSONDecodeError, ValueError):
            # Fallback to base chunker
            yield from self.base_chunker.chunk(artifact)

    def _chunk_json_structure(self, artifact: Artifact, data: Any, content: str) -> Iterator[Chunk]:
        """
        Chunk JSON preserving atomic boundaries.

        Args:
            artifact: Original artifact
            data: Parsed JSON data
            content: Original JSON string

        Yields:
            Chunk objects
        """
        # For now, if JSON is small enough, keep it atomic
        import tiktoken

        encoding = tiktoken.get_encoding("cl100k_base")
        tokens = encoding.encode(content)

        if len(tokens) <= self.config.token_budget:
            # Atomic JSON chunk
            yield Chunk(
                artifact_id=artifact.artifact_id,
                start_offset=0,
                end_offset=len(content),
                text=content,
                metadata={"is_json": True, "chunker": "json_atomic"},
            )
        else:
            # Split JSON at safe boundaries (object/list boundaries)
            yield from self._split_json_at_boundaries(artifact, data, content)

    def _split_json_at_boundaries(self, artifact: Artifact, data: Any, content: str) -> Iterator[Chunk]:
        """
        Split JSON at safe boundaries (object/list keys).

        Args:
            artifact: Original artifact
            data: Parsed JSON data
            content: Original JSON string

        Yields:
            Chunk objects
        """
        # Simple approach: if it's a dict, chunk by keys
        # If it's a list, chunk by items
        # Otherwise, fall back to base chunker

        if isinstance(data, dict):
            # Chunk by top-level keys
            for key, value in data.items():
                key_json = json.dumps({key: value}, indent=2)
                # Find position in original content (approximate)
                key_str = f'"{key}"'
                start_pos = content.find(key_str)
                if start_pos >= 0:
                    # Find end of this key-value pair (simplified)
                    end_pos = self._find_json_value_end(content, start_pos)
                    chunk_text = content[start_pos:end_pos]

                    yield Chunk(
                        artifact_id=artifact.artifact_id,
                        start_offset=start_pos,
                        end_offset=end_pos,
                        text=chunk_text,
                        metadata={"is_json": True, "json_key": key, "chunker": "json_atomic"},
                    )
        elif isinstance(data, list):
            # Chunk by list items
            for i, item in enumerate(data):
                item_json = json.dumps(item, indent=2)
                # Approximate position (simplified)
                # In practice, would need more sophisticated parsing
                temp_artifact = Artifact(
                    artifact_id=artifact.artifact_id,
                    source_ref=artifact.source_ref,
                    artifact_path=artifact.artifact_path,
                    artifact_type=artifact.artifact_type,
                    content=item_json,
                )
                for chunk in self.base_chunker.chunk(temp_artifact):
                    yield Chunk(
                        artifact_id=artifact.artifact_id,
                        start_offset=chunk.start_offset,  # Approximate
                        end_offset=chunk.end_offset,
                        text=chunk.text,
                        metadata={**chunk.metadata, "is_json": True, "json_index": i},
                    )
        else:
            # Fallback to base chunker
            yield from self.base_chunker.chunk(artifact)

    def _find_json_value_end(self, content: str, start_pos: int) -> int:
        """
        Find end of JSON value starting at position.

        Args:
            content: JSON content
            start_pos: Start position

        Returns:
            End position
        """
        # Simple brace matching
        brace_count = 0
        in_string = False
        escape_next = False

        for i in range(start_pos, len(content)):
            char = content[i]

            if escape_next:
                escape_next = False
                continue

            if char == "\\":
                escape_next = True
                continue

            if char == '"' and not escape_next:
                in_string = not in_string
                continue

            if in_string:
                continue

            if char in "{[":
                brace_count += 1
            elif char in "}]":
                brace_count -= 1
                if brace_count == 0:
                    # Find next comma or end
                    for j in range(i + 1, len(content)):
                        if content[j] == ",":
                            return j + 1
                        if content[j] not in " \n\t\r":
                            return j
                    return len(content)

            if char == "," and brace_count == 0:
                return i + 1

        return len(content)

