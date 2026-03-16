"""Tests for markdown fence chunker."""

import pytest

from ragchunk.core.config import ChunkerConfig
from ragchunk.core.types import Artifact, SourceRef
from ragchunk.chunk.markdown_fences import MarkdownFenceChunker


def test_preserve_code_fence():
    """Code fences are preserved as atomic chunks."""
    config = ChunkerConfig(token_budget=10, preserve_markdown_fences=True)
    chunker = MarkdownFenceChunker(config)

    content = """# Document

```python
def hello():
    print("world")
```

More text here.
"""
    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.md",
        artifact_type="file",
        content=content,
    )

    chunks = list(chunker.chunk(artifact))
    # Should have at least one chunk with code fence
    fence_chunks = [c for c in chunks if c.metadata.get("is_code_fence")]
    assert len(fence_chunks) > 0
    assert "```python" in fence_chunks[0].text or "def hello" in fence_chunks[0].text


def test_fence_balance():
    """Code fences are properly balanced."""
    config = ChunkerConfig(token_budget=20, preserve_markdown_fences=True)
    chunker = MarkdownFenceChunker(config)

    content = """Text

```python
code
```

More text.
"""
    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.md",
        artifact_type="file",
        content=content,
    )

    chunks = list(chunker.chunk(artifact))
    # Check that fence chunks have balanced fences
    for chunk in chunks:
        if chunk.metadata.get("is_code_fence"):
            fence_count = chunk.text.count("```")
            assert fence_count % 2 == 0  # Even number of fences (pairs)


def test_no_fences_fallback():
    """Content without fences uses base chunker."""
    config = ChunkerConfig(token_budget=10, preserve_markdown_fences=True)
    chunker = MarkdownFenceChunker(config)

    content = "Just regular text without any code fences."
    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.txt",
        artifact_type="file",
        content=content,
    )

    chunks = list(chunker.chunk(artifact))
    assert len(chunks) > 0
    # Should not have fence metadata
    assert not any(c.metadata.get("is_code_fence") for c in chunks)

