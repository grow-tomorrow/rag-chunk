"""Tests for deterministic hashing."""

import pytest

from ragchunk.core.hashing import (
    artifact_id,
    artifact_record_id,
    chunk_record_id,
    stable_hash,
)
from ragchunk.core.types import SourceRef


def test_stable_hash_deterministic():
    """Same inputs produce identical hashes."""
    hash1 = stable_hash("test", 123, "data")
    hash2 = stable_hash("test", 123, "data")
    assert hash1 == hash2
    assert len(hash1) == 64  # SHA256 hex length


def test_stable_hash_different_inputs():
    """Different inputs produce different hashes."""
    hash1 = stable_hash("test", 123)
    hash2 = stable_hash("test", 124)
    assert hash1 != hash2


def test_artifact_id_deterministic():
    """Same artifact inputs produce identical IDs."""
    source_ref = SourceRef(path="/repo", version="v1", logical_id="file1")
    id1 = artifact_id(source_ref, "path/to/file.py", "file", "1.0.0")
    id2 = artifact_id(source_ref, "path/to/file.py", "file", "1.0.0")
    assert id1 == id2


def test_artifact_id_version_sensitive():
    """Changing normalizer version changes artifact ID."""
    source_ref = SourceRef(path="/repo", version="v1", logical_id="file1")
    id1 = artifact_id(source_ref, "path/to/file.py", "file", "1.0.0")
    id2 = artifact_id(source_ref, "path/to/file.py", "file", "1.0.1")
    assert id1 != id2


def test_chunk_record_id_deterministic():
    """Same chunk inputs produce identical IDs."""
    artifact_id_str = "abc123"
    id1 = chunk_record_id(artifact_id_str, 0, 100, "1.0.0", "1.0.0")
    id2 = chunk_record_id(artifact_id_str, 0, 100, "1.0.0", "1.0.0")
    assert id1 == id2


def test_chunk_record_id_chunker_version_sensitive():
    """Changing chunker version changes chunk record ID."""
    artifact_id_str = "abc123"
    id1 = chunk_record_id(artifact_id_str, 0, 100, "1.0.0", "1.0.0")
    id2 = chunk_record_id(artifact_id_str, 0, 100, "1.0.1", "1.0.0")
    assert id1 != id2


def test_chunk_record_id_offset_sensitive():
    """Changing offsets changes chunk record ID."""
    artifact_id_str = "abc123"
    id1 = chunk_record_id(artifact_id_str, 0, 100, "1.0.0", "1.0.0")
    id2 = chunk_record_id(artifact_id_str, 0, 101, "1.0.0", "1.0.0")
    assert id1 != id2


def test_artifact_record_id_deterministic():
    """Same artifact record inputs produce identical IDs."""
    artifact_id_str = "abc123"
    id1 = artifact_record_id(artifact_id_str, "1.0.0", "model-v1")
    id2 = artifact_record_id(artifact_id_str, "1.0.0", "model-v1")
    assert id1 == id2


def test_artifact_record_id_pooling_version_sensitive():
    """Changing pooling strategy version changes artifact record ID."""
    artifact_id_str = "abc123"
    id1 = artifact_record_id(artifact_id_str, "1.0.0", "model-v1")
    id2 = artifact_record_id(artifact_id_str, "1.0.1", "model-v1")
    assert id1 != id2


def test_artifact_record_id_model_sensitive():
    """Changing embed model changes artifact record ID."""
    artifact_id_str = "abc123"
    id1 = artifact_record_id(artifact_id_str, "1.0.0", "model-v1")
    id2 = artifact_record_id(artifact_id_str, "1.0.0", "model-v2")
    assert id1 != id2


def test_artifact_record_id_no_embedding():
    """Artifact record ID works without embedding model."""
    artifact_id_str = "abc123"
    id1 = artifact_record_id(artifact_id_str, "1.0.0", None)
    id2 = artifact_record_id(artifact_id_str, "1.0.0", None)
    assert id1 == id2
    assert id1 != artifact_record_id(artifact_id_str, "1.0.0", "model-v1")

