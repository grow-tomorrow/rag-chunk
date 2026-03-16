"""Tests for token budget chunker."""

import pytest

from ragchunk.core.config import ChunkerConfig
from ragchunk.core.types import Artifact, SourceRef
from ragchunk.chunk.token_budget import TokenBudgetChunker


def test_chunk_small_content():
    """Small content produces single chunk."""
    config = ChunkerConfig(token_budget=512, overlap=50)
    chunker = TokenBudgetChunker(config)

    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.txt",
        artifact_type="file",
        content="Short text here.",
    )

    chunks = list(chunker.chunk(artifact))
    assert len(chunks) == 1
    assert chunks[0].text == "Short text here."
    assert chunks[0].start_offset == 0
    assert chunks[0].end_offset == len(artifact.content)


def test_chunk_large_content():
    """Large content is split into multiple chunks."""
    config = ChunkerConfig(token_budget=10, overlap=2)  # Small budget for testing
    chunker = TokenBudgetChunker(config)

    # Create content that will exceed token budget
    content = " ".join(["word"] * 50)  # Many words
    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.txt",
        artifact_type="file",
        content=content,
    )

    chunks = list(chunker.chunk(artifact))
    assert len(chunks) > 1
    assert all(chunk.artifact_id == "test123" for chunk in chunks)


def test_chunk_deterministic():
    """Chunking is deterministic across runs."""
    config = ChunkerConfig(token_budget=20, overlap=5)
    chunker = TokenBudgetChunker(config)

    content = " ".join(["sentence"] * 30)
    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.txt",
        artifact_type="file",
        content=content,
    )

    chunks1 = list(chunker.chunk(artifact))
    chunks2 = list(chunker.chunk(artifact))

    assert len(chunks1) == len(chunks2)
    for c1, c2 in zip(chunks1, chunks2):
        assert c1.start_offset == c2.start_offset
        assert c1.end_offset == c2.end_offset
        assert c1.text == c2.text


def test_chunk_overlap():
    """Chunks have overlap."""
    config = ChunkerConfig(token_budget=15, overlap=5)
    chunker = TokenBudgetChunker(config)

    content = " ".join(["word"] * 40)
    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.txt",
        artifact_type="file",
        content=content,
    )

    chunks = list(chunker.chunk(artifact))
    if len(chunks) > 1:
        # Check that chunks overlap (simplified check)
        assert chunks[0].end_offset > chunks[1].start_offset or chunks[1].start_offset < chunks[0].end_offset

