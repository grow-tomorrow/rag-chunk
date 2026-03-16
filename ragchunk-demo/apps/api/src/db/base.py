"""Base vector database interface."""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional


class VectorDB(ABC):
    """Abstract vector database interface."""

    @abstractmethod
    def create_collection(self, collection_name: str, dimension: int) -> bool:
        """
        Create a collection.

        Args:
            collection_name: Name of collection
            dimension: Embedding dimension

        Returns:
            True if created successfully
        """
        pass

    @abstractmethod
    def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a collection.

        Args:
            collection_name: Name of collection

        Returns:
            True if deleted successfully
        """
        pass

    @abstractmethod
    def index_records(self, collection_name: str, records: List[Dict]) -> int:
        """
        Index records into collection.

        Args:
            collection_name: Name of collection
            records: List of records with embeddings

        Returns:
            Number of records indexed
        """
        pass

    @abstractmethod
    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        top_k: int = 10,
        filters: Optional[Dict] = None,
    ) -> List[Dict]:
        """
        Search for similar vectors.

        Args:
            collection_name: Name of collection
            query_vector: Query embedding vector
            top_k: Number of results
            filters: Optional filters

        Returns:
            List of search results with scores
        """
        pass

    @abstractmethod
    def list_collections(self) -> List[str]:
        """List collection names visible to the adapter."""
        pass

