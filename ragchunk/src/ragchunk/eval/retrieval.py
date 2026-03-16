"""Retrieval evaluation metrics."""

from typing import Dict, List, Set

import numpy as np


def recall_at_k(ranked_artifact_ids: List[str], expected_artifact_ids: Set[str], k: int) -> float:
    """
    Calculate recall@k.

    Args:
        ranked_artifact_ids: Ranked list of artifact IDs
        expected_artifact_ids: Set of expected artifact IDs
        k: Number of top results to consider

    Returns:
        Recall@k score (0.0 to 1.0)
    """
    if not expected_artifact_ids:
        return 0.0

    top_k = ranked_artifact_ids[:k]
    relevant_found = len(set(top_k) & expected_artifact_ids)
    return relevant_found / len(expected_artifact_ids)


def mean_reciprocal_rank(ranked_artifact_ids: List[str], expected_artifact_ids: Set[str]) -> float:
    """
    Calculate Mean Reciprocal Rank (MRR).

    Args:
        ranked_artifact_ids: Ranked list of artifact IDs
        expected_artifact_ids: Set of expected artifact IDs

    Returns:
        MRR score (0.0 to 1.0)
    """
    if not expected_artifact_ids:
        return 0.0

    for i, artifact_id in enumerate(ranked_artifact_ids):
        if artifact_id in expected_artifact_ids:
            return 1.0 / (i + 1)

    return 0.0


def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """
    Calculate cosine similarity between two vectors.

    Args:
        vec1: First vector
        vec2: Second vector

    Returns:
        Cosine similarity (-1.0 to 1.0)
    """
    v1 = np.array(vec1)
    v2 = np.array(vec2)

    dot_product = np.dot(v1, v2)
    norm1 = np.linalg.norm(v1)
    norm2 = np.linalg.norm(v2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return float(dot_product / (norm1 * norm2))


def rank_by_similarity(
    query_embedding: List[float], artifact_records: List[Dict], top_k: int = 10
) -> List[str]:
    """
    Rank artifact records by similarity to query.

    Args:
        query_embedding: Query embedding vector
        artifact_records: List of artifact records with embeddings
        top_k: Number of top results to return

    Returns:
        List of artifact IDs ranked by similarity
    """
    similarities = []
    for record in artifact_records:
        if record.get("embedding"):
            sim = cosine_similarity(query_embedding, record["embedding"])
            similarities.append((sim, record["artifact_id"]))

    # Sort by similarity (descending)
    similarities.sort(key=lambda x: x[0], reverse=True)
    return [artifact_id for _, artifact_id in similarities[:top_k]]


def evaluate_retrieval(
    queries: List[Dict[str, any]], artifact_records: List[Dict], k_values: List[int] = [1, 5, 10]
) -> Dict[str, float]:
    """
    Evaluate retrieval performance.

    Args:
        queries: List of queries with 'embedding' and 'expected_artifact_ids'
        artifact_records: List of artifact records with embeddings
        k_values: List of k values for recall@k

    Returns:
        Dict with evaluation metrics
    """
    results = {}

    all_recall_scores = {k: [] for k in k_values}
    all_mrr_scores = []

    for query in queries:
        query_embedding = query.get("embedding")
        expected_ids = set(query.get("expected_artifact_ids", []))

        if not query_embedding or not expected_ids:
            continue

        # Rank artifacts
        ranked_ids = rank_by_similarity(query_embedding, artifact_records, top_k=max(k_values))

        # Calculate metrics
        for k in k_values:
            recall = recall_at_k(ranked_ids, expected_ids, k)
            all_recall_scores[k].append(recall)

        mrr = mean_reciprocal_rank(ranked_ids, expected_ids)
        all_mrr_scores.append(mrr)

    # Aggregate results
    for k in k_values:
        if all_recall_scores[k]:
            results[f"recall@{k}"] = float(np.mean(all_recall_scores[k]))

    if all_mrr_scores:
        results["mrr"] = float(np.mean(all_mrr_scores))

    return results

