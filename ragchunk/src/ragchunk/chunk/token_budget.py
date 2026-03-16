"""Token-budget based chunking with deterministic overlap."""

from typing import Iterator

import tiktoken

from ragchunk.core.config import ChunkerConfig
from ragchunk.core.types import Artifact, Chunk

from .base import Chunker


class TokenBudgetChunker(Chunker):
    """Chunker that respects token budgets with deterministic overlap."""

    def __init__(self, config: ChunkerConfig):
        """
        Initialize token budget chunker.

        Args:
            config: Chunker configuration
        """
        self.config = config
        # Use cl100k_base (GPT-4 tokenizer) for determinism
        self.encoding = tiktoken.get_encoding("cl100k_base")

    def _count_tokens(self, text: str) -> int:
        """
        Count tokens in text.

        Args:
            text: Text to count

        Returns:
            Number of tokens
        """
        return len(self.encoding.encode(text))

    def chunk(self, artifact: Artifact) -> Iterator[Chunk]:
        """
        Chunk artifact respecting token budget.

        Args:
            artifact: Artifact to chunk

        Yields:
            Chunk objects
        """
        content = artifact.content
        if not content:
            return

        # Calculate character positions for token boundaries
        tokens = self.encoding.encode(content)
        char_positions = self._token_to_char_positions(content, tokens)

        start_char = 0
        while start_char < len(content):
            # Find end position for this chunk
            end_char = self._find_chunk_end(
                content, start_char, char_positions, self.config.token_budget
            )

            # Extract chunk text
            chunk_text = content[start_char:end_char]

            yield Chunk(
                artifact_id=artifact.artifact_id,
                start_offset=start_char,
                end_offset=end_char,
                text=chunk_text,
                metadata={"chunker": "token_budget"},
            )

            # Move start position with overlap
            if end_char >= len(content):
                break

            # Calculate overlap in characters
            overlap_chars = self._find_overlap_start(
                content, start_char, end_char, char_positions, self.config.overlap
            )
            start_char = max(start_char + 1, overlap_chars)  # Ensure progress

    def _token_to_char_positions(self, text: str, tokens: list[int]) -> list[int]:
        """
        Map token indices to character positions.

        Args:
            text: Original text
            tokens: Token IDs

        Returns:
            List of character positions for each token start
        """
        positions = []
        decoded = self.encoding.decode(tokens)
        # Approximate: tokens map roughly to characters
        # For exact mapping, we'd need to decode token by token
        char_idx = 0
        for token in tokens:
            positions.append(char_idx)
            # Approximate token length in chars
            try:
                token_str = self.encoding.decode([token])
                char_idx += len(token_str)
            except Exception:
                char_idx += 1
        return positions

    def _find_chunk_end(
        self, content: str, start_char: int, char_positions: list[int], token_budget: int
    ) -> int:
        """
        Find end character position for chunk respecting token budget.

        Args:
            content: Full content
            start_char: Start character position
            char_positions: Token to character mapping
            token_budget: Maximum tokens

        Returns:
            End character position
        """
        # Simple approach: count tokens in substring
        remaining = content[start_char:]
        tokens = self.encoding.encode(remaining)

        if len(tokens) <= token_budget:
            return len(content)

        # Find position for token_budget tokens
        selected_tokens = tokens[:token_budget]
        decoded = self.encoding.decode(selected_tokens)
        # Find position in original content
        end_pos = start_char + len(decoded)
        return min(end_pos, len(content))

    def _find_overlap_start(
        self, content: str, start_char: int, end_char: int, char_positions: list[int], overlap_tokens: int
    ) -> int:
        """
        Find overlap start position.

        Args:
            content: Full content
            start_char: Current chunk start
            end_char: Current chunk end
            char_positions: Token to character mapping
            overlap_tokens: Number of overlap tokens

        Returns:
            Overlap start character position
        """
        chunk_text = content[start_char:end_char]
        tokens = self.encoding.encode(chunk_text)

        if len(tokens) <= overlap_tokens:
            return start_char

        # Get last overlap_tokens tokens
        overlap_token_ids = tokens[-overlap_tokens:]
        overlap_text = self.encoding.decode(overlap_token_ids)

        # Find this text in the chunk
        overlap_start = chunk_text.rfind(overlap_text)
        if overlap_start >= 0:
            return start_char + overlap_start
        return end_char - len(overlap_text)

