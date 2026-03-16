"""Tests for pooling strategies."""

import pytest

from ragchunk.core.types import Record
from ragchunk.pool.artifact_mean import ArtifactMeanPooling
from ragchunk.pool.weighted import WeightedPooling


def test_mean_pooling():
    """Mean pooling works correctly."""
    strategy = ArtifactMeanPooling(strategy_version="1.0.0")

    chunk_records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            text="Chunk 1",
            embedding=[1.0, 2.0, 3.0],
            metadata={"embed_model_id": "model-v1"},
        ),
        Record(
            kind="chunk",
            record_id="r2",
            artifact_id="a1",
            modality="text",
            text="Chunk 2",
            embedding=[4.0, 5.0, 6.0],
            metadata={"embed_model_id": "model-v1"},
        ),
    ]

    artifact_record = strategy.pool(chunk_records)

    assert artifact_record.kind == "artifact"
    assert artifact_record.artifact_id == "a1"
    assert artifact_record.embedding == [2.5, 3.5, 4.5]  # Mean
    assert artifact_record.metadata["pooling_strategy"] == "mean"
    assert artifact_record.metadata["child_record_ids"] == ["r1", "r2"]
    assert artifact_record.metadata["child_count"] == 2


def test_mean_pooling_deterministic():
    """Mean pooling is deterministic."""
    strategy = ArtifactMeanPooling(strategy_version="1.0.0")

    chunk_records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            embedding=[1.0, 2.0],
            metadata={"embed_model_id": "model-v1"},
        ),
        Record(
            kind="chunk",
            record_id="r2",
            artifact_id="a1",
            modality="text",
            embedding=[3.0, 4.0],
            metadata={"embed_model_id": "model-v1"},
        ),
    ]

    record1 = strategy.pool(chunk_records)
    record2 = strategy.pool(chunk_records)

    assert record1.record_id == record2.record_id
    assert record1.embedding == record2.embedding


def test_mean_pooling_version_sensitive():
    """Changing strategy version changes record ID."""
    strategy1 = ArtifactMeanPooling(strategy_version="1.0.0")
    strategy2 = ArtifactMeanPooling(strategy_version="1.0.1")

    chunk_records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            embedding=[1.0, 2.0],
            metadata={"embed_model_id": "model-v1"},
        ),
    ]

    record1 = strategy1.pool(chunk_records)
    record2 = strategy2.pool(chunk_records)

    assert record1.record_id != record2.record_id
    assert record1.embedding == record2.embedding  # Same embedding, different ID


def test_weighted_pooling():
    """Weighted pooling works correctly."""
    strategy = WeightedPooling(strategy_version="1.0.0", weights={"field": 2.0})

    chunk_records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            embedding=[1.0, 2.0],
            metadata={"embed_model_id": "model-v1", "field": "title"},
        ),
        Record(
            kind="chunk",
            record_id="r2",
            artifact_id="a1",
            modality="text",
            embedding=[3.0, 4.0],
            metadata={"embed_model_id": "model-v1"},
        ),
    ]

    artifact_record = strategy.pool(chunk_records)

    assert artifact_record.kind == "artifact"
    assert artifact_record.metadata["pooling_strategy"] == "weighted"
    assert "child_weights" in artifact_record.metadata
    # r1 should have weight 2.0, r2 should have weight 1.0
    weights = artifact_record.metadata["child_weights"]
    assert weights[0] == 2.0
    assert weights[1] == 1.0


def test_pooling_provenance():
    """Pooling tracks provenance correctly."""
    strategy = ArtifactMeanPooling()

    chunk_records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            embedding=[1.0, 2.0],
            metadata={"embed_model_id": "model-v1"},
        ),
        Record(
            kind="chunk",
            record_id="r2",
            artifact_id="a1",
            modality="text",
            embedding=[3.0, 4.0],
            metadata={"embed_model_id": "model-v1"},
        ),
    ]

    artifact_record = strategy.pool(chunk_records)

    assert "child_record_ids" in artifact_record.metadata
    assert set(artifact_record.metadata["child_record_ids"]) == {"r1", "r2"}

