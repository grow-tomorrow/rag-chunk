"""Tests for retrieval evaluation."""

import pytest

from ragchunk.eval.retrieval import (
    cosine_similarity,
    evaluate_retrieval,
    mean_reciprocal_rank,
    recall_at_k,
)


def test_recall_at_k():
    """Recall@k calculation works."""
    ranked = ["a1", "a2", "a3", "a4", "a5"]
    expected = {"a2", "a4"}

    assert recall_at_k(ranked, expected, k=1) == 0.0  # None in top 1
    assert recall_at_k(ranked, expected, k=2) == 0.5  # a2 in top 2
    assert recall_at_k(ranked, expected, k=5) == 1.0  # Both in top 5


def test_mean_reciprocal_rank():
    """MRR calculation works."""
    ranked = ["a1", "a2", "a3"]
    expected = {"a2"}

    assert mean_reciprocal_rank(ranked, expected) == 0.5  # a2 is at position 2, so 1/2

    expected2 = {"a1"}
    assert mean_reciprocal_rank(ranked, expected2) == 1.0  # a1 is at position 1, so 1/1


def test_cosine_similarity():
    """Cosine similarity calculation works."""
    vec1 = [1.0, 0.0]
    vec2 = [1.0, 0.0]
    assert abs(cosine_similarity(vec1, vec2) - 1.0) < 0.001  # Identical vectors

    vec3 = [0.0, 1.0]
    assert abs(cosine_similarity(vec1, vec3)) < 0.001  # Orthogonal vectors


def test_evaluate_retrieval():
    """Retrieval evaluation works."""
    queries = [
        {
            "embedding": [1.0, 0.0, 0.0],
            "expected_artifact_ids": ["a1"],
        },
        {
            "embedding": [0.0, 1.0, 0.0],
            "expected_artifact_ids": ["a2"],
        },
    ]

    artifact_records = [
        {"artifact_id": "a1", "embedding": [1.0, 0.0, 0.0]},  # Matches query 1
        {"artifact_id": "a2", "embedding": [0.0, 1.0, 0.0]},  # Matches query 2
        {"artifact_id": "a3", "embedding": [0.0, 0.0, 1.0]},  # Doesn't match
    ]

    results = evaluate_retrieval(queries, artifact_records, k_values=[1, 2])

    assert "recall@1" in results
    assert "recall@2" in results
    assert "mrr" in results

