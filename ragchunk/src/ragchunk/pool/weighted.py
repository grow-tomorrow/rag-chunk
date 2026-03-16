"""Weighted pooling strategy."""

from typing import Dict, List, Optional

import numpy as np

from ragchunk.core.hashing import artifact_record_id
from ragchunk.core.types import Record

from .base import PoolingStrategy


class WeightedPooling(PoolingStrategy):
    """Weighted pooling of chunk embeddings."""

    def __init__(
        self,
        strategy_version: str = "1.0.0",
        weights: Optional[Dict[str, float]] = None,
        time_decay: Optional[float] = None,
    ):
        """
        Initialize weighted pooling.

        Args:
            strategy_version: Strategy version for determinism
            weights: Weights by metadata key (e.g., {"field": 2.0, "type": 1.5})
            time_decay: Time decay factor (if None, no time decay)
        """
        self.strategy_version = strategy_version
        self.weights = weights or {}
        self.time_decay = time_decay

    def _get_weight(self, chunk: Record) -> float:
        """
        Calculate weight for a chunk.

        Args:
            chunk: Chunk record

        Returns:
            Weight value
        """
        weight = 1.0

        # Apply metadata-based weights
        if self.weights and chunk.metadata:
            for key, multiplier in self.weights.items():
                if key in chunk.metadata:
                    weight *= multiplier

        # Apply time decay if configured
        if self.time_decay is not None and chunk.metadata:
            # Assume timestamp in metadata (if present)
            timestamp = chunk.metadata.get("timestamp")
            if timestamp:
                # Simple exponential decay
                # In practice, would need actual time calculation
                weight *= self.time_decay

        return weight

    def pool(self, chunk_records: List[Record]) -> Record:
        """
        Pool chunk records using weighted mean.

        Args:
            chunk_records: List of chunk records

        Returns:
            Artifact record with weighted-pooled embedding
        """
        if not chunk_records:
            raise ValueError("Cannot pool empty list of chunk records")

        # Get artifact ID from first chunk
        artifact_id = chunk_records[0].artifact_id

        # Collect embeddings with weights
        weighted_embeddings = []
        weights = []
        child_record_ids = []
        child_weights = []

        for chunk in chunk_records:
            if chunk.embedding:
                weight = self._get_weight(chunk)
                weighted_embeddings.append(np.array(chunk.embedding) * weight)
                weights.append(weight)
                child_record_ids.append(chunk.record_id)
                child_weights.append(weight)

        if not weighted_embeddings:
            raise ValueError("No embeddings found in chunk records")

        # Weighted mean pool
        total_weight = sum(weights)
        if total_weight == 0:
            # Fallback to unweighted mean
            embedding_array = np.array([e / w if w > 0 else e for e, w in zip(weighted_embeddings, weights)])
            pooled = np.mean(embedding_array, axis=0).tolist()
        else:
            pooled = (sum(weighted_embeddings) / total_weight).tolist()

        # Get embed model ID from metadata
        embed_model_id = None
        if chunk_records and chunk_records[0].metadata:
            embed_model_id = chunk_records[0].metadata.get("embed_model_id")

        # Create artifact record
        record_id = artifact_record_id(artifact_id, self.strategy_version, embed_model_id)

        return Record(
            kind="artifact",
            record_id=record_id,
            artifact_id=artifact_id,
            modality="text",
            embedding=pooled,
            metadata={
                "pooling_strategy": "weighted",
                "pooling_strategy_version": self.strategy_version,
                "child_record_ids": child_record_ids,
                "child_weights": child_weights,
                "child_count": len(child_record_ids),
            },
        )

