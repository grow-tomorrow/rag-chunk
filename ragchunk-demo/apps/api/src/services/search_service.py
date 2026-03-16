"""Search service."""

import json
from typing import Dict, List, Optional, Tuple

from src.db.factory import get_vector_db
from src.models.search import ExplainMetadata, SearchResult
from src.settings import DATA_DIR
from src.services.job_manager import JobManager


class SearchService:
    """Service for vector similarity search."""

    @staticmethod
    def _get_embedding_provider_from_job(collection_name: Optional[str] = None, job_id: Optional[str] = None):
        """
        Get embedding provider config from job.

        Args:
            collection_name: Collection name (e.g., "job_123" or "demo_abc")
            job_id: Direct job ID

        Returns:
            Tuple of (provider instance, model_id, dimension)
        """
        # Extract job_id from collection_name if needed
        if not job_id and collection_name:
            if collection_name.startswith("job_"):
                job_id = collection_name[4:]
            else:
                # Try to find job by collection name
                jobs_dir = DATA_DIR / "jobs"
                for job_file in jobs_dir.glob("*.json"):
                    with open(job_file, "r") as f:
                        job_data = json.load(f)
                        if job_data.get("collection_name") == collection_name:
                            job_id = job_data["job_id"]
                            break

        if not job_id:
            # Use default provider
            from ragchunk.embed.st_provider import SentenceTransformersProvider

            provider = SentenceTransformersProvider()
            return provider, provider.model_id(), 384  # Default dimension

        # Load job config
        job = JobManager.get_job(job_id)
        if not job:
            # Fallback to default
            from ragchunk.embed.st_provider import SentenceTransformersProvider

            provider = SentenceTransformersProvider()
            return provider, provider.model_id(), 384

        config_overrides = job.get("config_overrides", {})
        embed_config = config_overrides.get("embed", {})

        provider_name = embed_config.get("provider", "sentence-transformers")
        model_id = embed_config.get("model_id", "all-MiniLM-L6-v2")

        if provider_name == "noop":
            from ragchunk.embed.noop_provider import NoopEmbeddingProvider

            provider = NoopEmbeddingProvider()
            return provider, provider.model_id(), 384  # Noop uses fixed dim
        elif provider_name == "sentence-transformers":
            from ragchunk.embed.st_provider import SentenceTransformersProvider

            provider = SentenceTransformersProvider(model_name=model_id)
            # Get dimension from first record in collection or default
            dimension = 384  # Default for all-MiniLM-L6-v2
            if model_id != "all-MiniLM-L6-v2":
                # Could load model to get dimension, but for now use default
                dimension = 384
            return provider, provider.model_id(), dimension
        else:
            raise ValueError(f"Unknown embedding provider: {provider_name}")

    @staticmethod
    def search(
        collection_name: str,
        query: str,
        top_k: int = 10,
        filters: Optional[Dict] = None,
        job_id: Optional[str] = None,
    ) -> Tuple[List[SearchResult], ExplainMetadata]:
        """
        Search for similar records using text query.

        Args:
            collection_name: Collection name
            query: Search query text
            top_k: Number of results
            filters: Optional filters
            job_id: Optional job ID for config lookup

        Returns:
            Tuple of (results list, explain metadata)
        """
        # Get embedding provider
        provider, model_id, dimension = SearchService._get_embedding_provider_from_job(
            collection_name, job_id
        )

        # Embed query
        query_vector = provider.embed_texts([query])[0]

        # Search with vector
        results, explain = SearchService.search_with_vector(
            collection_name, query_vector, top_k=top_k, filters=filters, model_id=model_id, dimension=dimension
        )

        return results, explain

    @staticmethod
    def search_with_vector(
        collection_name: str,
        query_vector: List[float],
        top_k: int = 10,
        filters: Optional[Dict] = None,
        model_id: Optional[str] = None,
        dimension: Optional[int] = None,
    ) -> Tuple[List[SearchResult], ExplainMetadata]:
        """
        Search with pre-embedded query vector.

        Args:
            collection_name: Collection name
            query_vector: Query embedding vector
            top_k: Number of results
            filters: Optional filters
            model_id: Optional embedding model ID for explain
            dimension: Optional embedding dimension for explain

        Returns:
            Tuple of (results list, explain metadata)
        """
        vector_db = get_vector_db()

        # Perform search
        db_results = vector_db.search(collection_name, query_vector, top_k=top_k, filters=filters)

        # Get model info if not provided
        if not model_id or not dimension:
            # Try to infer from collection/job
            provider, model_id, dimension = SearchService._get_embedding_provider_from_job(collection_name)

        # Format results with explain fields
        search_results = []
        for result in db_results:
            payload = result.get("payload", {})
            metadata = payload.get("metadata", {})
            text = payload.get("text", "")

            # Extract explain fields from metadata
            artifact_type = metadata.get("artifact_type") or payload.get("artifact_type")
            signature = metadata.get("signature")
            file_path = metadata.get("file_path") or payload.get("file_path")
            start_line = metadata.get("start_line") or payload.get("start_line")
            end_line = metadata.get("end_line") or payload.get("end_line")
            source_ref = metadata.get("source_ref") or payload.get("source_ref")

            # Generate preview (first 300-500 chars)
            preview = None
            if text:
                preview = text[:500] if len(text) > 500 else text
                if len(text) > 500:
                    preview += "..."

            search_results.append(
                SearchResult(
                    record_id=result.get("record_id", ""),
                    artifact_id=payload.get("artifact_id", ""),
                    kind=payload.get("kind", ""),
                    text=text,
                    score=result.get("score", 0.0),
                    metadata=metadata,
                    artifact_type=artifact_type,
                    signature=signature,
                    confidence=result.get("score", 0.0),  # Use score as confidence
                    file_path=file_path,
                    start_line=start_line,
                    end_line=end_line,
                    preview=preview,
                    source_ref=source_ref,
                )
            )

        # Create explain metadata
        explain = ExplainMetadata(
            embedding_model=model_id or "unknown",
            embedding_dim=dimension or len(query_vector),
            collection_name=collection_name,
            top_k=top_k,
            total_candidates=len(db_results),  # Approximate
            filters_summary=filters,
        )

        return search_results, explain

