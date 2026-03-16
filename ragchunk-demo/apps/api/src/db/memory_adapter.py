"""In-memory vector database adapter for tests and local smoke runs."""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np

from src.db.base import VectorDB


class MemoryAdapter(VectorDB):
    """Simple in-memory vector store with cosine similarity search."""

    _collections: dict[str, list[Dict]] = {}

    def create_collection(self, collection_name: str, dimension: int) -> bool:
        self._collections.setdefault(collection_name, [])
        return True

    def delete_collection(self, collection_name: str) -> bool:
        self._collections.pop(collection_name, None)
        return True

    def index_records(self, collection_name: str, records: List[Dict]) -> int:
        stored_records = []
        for record in records:
            embedding = record.get("embedding")
            if not embedding:
                continue

            stored_records.append(
                {
                    "record_id": record.get("record_id", ""),
                    "vector": np.array(embedding, dtype=float),
                    "payload": {
                        "artifact_id": record.get("artifact_id"),
                        "kind": record.get("kind"),
                        "text": record.get("text"),
                        "metadata": record.get("metadata", {}),
                    },
                }
            )

        self._collections[collection_name] = stored_records
        return len(stored_records)

    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        top_k: int = 10,
        filters: Optional[Dict] = None,
    ) -> List[Dict]:
        records = self._collections.get(collection_name, [])
        if not records:
            return []

        query = np.array(query_vector, dtype=float)
        query_norm = np.linalg.norm(query)
        results = []

        for record in records:
            payload = record["payload"]
            metadata = payload.get("metadata", {})
            if filters and any(metadata.get(key) != value for key, value in filters.items()):
                continue

            vector = record["vector"]
            denom = np.linalg.norm(vector) * query_norm
            score = 0.0 if denom == 0 else float(np.dot(vector, query) / denom)
            results.append(
                {
                    "record_id": record["record_id"],
                    "score": score,
                    "payload": payload,
                }
            )

        results.sort(key=lambda item: item["score"], reverse=True)
        return results[:top_k]

    def list_collections(self) -> List[str]:
        return sorted(self._collections.keys())
