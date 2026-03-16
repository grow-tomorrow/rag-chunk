"""Qdrant vector database adapter."""

import os
from typing import Dict, List, Optional

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, Filter, FieldCondition, MatchValue

from src.db.base import VectorDB


class QdrantAdapter(VectorDB):
    """Qdrant implementation of VectorDB."""

    def __init__(self, url: Optional[str] = None):
        """
        Initialize Qdrant adapter.

        Args:
            url: Qdrant URL (defaults to environment variable)
        """
        self.url = url or os.getenv("QDRANT_URL", "http://localhost:6333")
        self.client = QdrantClient(url=self.url)

    def create_collection(self, collection_name: str, dimension: int) -> bool:
        """Create a collection."""
        try:
            from qdrant_client.models import VectorParams

            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
            )
            return True
        except Exception:
            # Collection may already exist
            return False

    def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection."""
        try:
            self.client.delete_collection(collection_name=collection_name)
            return True
        except Exception:
            return False

    def index_records(self, collection_name: str, records: List[Dict]) -> int:
        """Index records into collection."""
        if not records:
            return 0

        # Determine dimension from first record
        first_embedding = records[0].get("embedding")
        if not first_embedding:
            return 0

        dimension = len(first_embedding)

        # Ensure collection exists
        self.create_collection(collection_name, dimension)

        # Prepare points
        points = []
        for record in records:
            embedding = record.get("embedding")
            if not embedding:
                continue

            points.append(
                PointStruct(
                    id=record.get("record_id", ""),
                    vector=embedding,
                    payload={
                        "artifact_id": record.get("artifact_id"),
                        "kind": record.get("kind"),
                        "text": record.get("text"),
                        "metadata": record.get("metadata", {}),
                    },
                )
            )

        # Upsert points
        self.client.upsert(collection_name=collection_name, points=points)
        return len(points)

    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        top_k: int = 10,
        filters: Optional[Dict] = None,
    ) -> List[Dict]:
        """Search for similar vectors."""
        # Build filter if provided
        query_filter = None
        if filters:
            conditions = []
            for key, value in filters.items():
                conditions.append(FieldCondition(key=key, match=MatchValue(value=value)))
            if conditions:
                query_filter = Filter(must=conditions)

        # Perform search
        results = self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=top_k,
            query_filter=query_filter,
        )

        # Format results
        formatted_results = []
        for result in results:
            formatted_results.append(
                {
                    "record_id": str(result.id),
                    "score": result.score,
                    "payload": result.payload,
                }
            )

        return formatted_results

    def list_collections(self) -> List[str]:
        """List available Qdrant collections."""
        return sorted(collection.name for collection in self.client.get_collections().collections)

