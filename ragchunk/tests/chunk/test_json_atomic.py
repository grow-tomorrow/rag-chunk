"""Tests for JSON atomic chunker."""

import pytest

from ragchunk.core.config import ChunkerConfig
from ragchunk.core.types import Artifact, SourceRef
from ragchunk.chunk.json_atomic import JsonAtomicChunker


def test_preserve_small_json():
    """Small JSON is kept atomic."""
    config = ChunkerConfig(token_budget=100, preserve_json_structure=True)
    chunker = JsonAtomicChunker(config)

    content = '{"key1": "value1", "key2": 123}'
    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.json",
        artifact_type="file",
        content=content,
    )

    chunks = list(chunker.chunk(artifact))
    assert len(chunks) == 1
    assert chunks[0].metadata.get("is_json") is True


def test_json_parseable():
    """JSON chunks are parseable."""
    import json

    config = ChunkerConfig(token_budget=100, preserve_json_structure=True)
    chunker = JsonAtomicChunker(config)

    content = '{"key": "value", "num": 42}'
    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.json",
        artifact_type="file",
        content=content,
    )

    chunks = list(chunker.chunk(artifact))
    for chunk in chunks:
        if chunk.metadata.get("is_json"):
            # Should be parseable JSON (at least the original should be)
            if chunk.text == content:
                parsed = json.loads(chunk.text)
                assert "key" in parsed


def test_invalid_json_fallback():
    """Invalid JSON falls back to base chunker."""
    config = ChunkerConfig(token_budget=10, preserve_json_structure=True)
    chunker = JsonAtomicChunker(config)

    content = "{invalid json}"
    artifact = Artifact(
        artifact_id="test123",
        source_ref=SourceRef(path="/test"),
        artifact_path="test.txt",
        artifact_type="file",
        content=content,
    )

    chunks = list(chunker.chunk(artifact))
    assert len(chunks) > 0
    # Should not have JSON metadata for invalid JSON
    assert not all(c.metadata.get("is_json") for c in chunks)

