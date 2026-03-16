"""Mean pooling strategy."""

from typing import List

import numpy as np

from ragchunk.core.hashing import artifact_record_id
from ragchunk.core.types import Record

from .base import PoolingStrategy


class ArtifactMeanPooling(PoolingStrategy):
    """Mean pooling of chunk embeddings."""

    def __init__(self, strategy_version: str = "1.0.0"):
        """
        Initialize mean pooling.

        Args:
            strategy_version: Strategy version for determinism
        """
        self.strategy_version = strategy_version

    def pool(self, chunk_records: List[Record]) -> Record:
        """
        Pool chunk records using mean.

        Args:
            chunk_records: List of chunk records

        Returns:
            Artifact record with mean-pooled embedding
        """
        if not chunk_records:
            raise ValueError("Cannot pool empty list of chunk records")

        # Get artifact ID from first chunk
        artifact_id = chunk_records[0].artifact_id

        # Collect embeddings
        embeddings = []
        child_record_ids = []
        for chunk in chunk_records:
            if chunk.embedding:
                embeddings.append(chunk.embedding)
                child_record_ids.append(chunk.record_id)

        if not embeddings:
            raise ValueError("No embeddings found in chunk records")

        # Mean pool
        embedding_array = np.array(embeddings)
        pooled = np.mean(embedding_array, axis=0).tolist()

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
                "pooling_strategy": "mean",
                "pooling_strategy_version": self.strategy_version,
                "child_record_ids": child_record_ids,
                "child_count": len(child_record_ids),
            },
        )

