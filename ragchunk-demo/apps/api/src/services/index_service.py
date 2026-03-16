"""Indexing service."""

import json
from typing import List, Optional

from src.db.factory import get_vector_db
from src.settings import JOBS_DIR, RECORDS_DIR


class IndexService:
    """Service for indexing records into vector DB."""

    @staticmethod
    def index_job_records(job_id: str, collection_name: Optional[str] = None) -> int:
        """
        Index records from a job into vector DB.

        Args:
            job_id: Job ID
            collection_name: Collection name (defaults to job_id)

        Returns:
            Number of records indexed
        """
        collection_name = collection_name or f"job_{job_id}"

        # Find pooled records file
        job_dir = RECORDS_DIR / job_id
        pooled_file = job_dir / "records_pooled.jsonl"

        if not pooled_file.exists():
            raise FileNotFoundError(f"Pooled records file not found: {pooled_file}")

        # Load records
        records = []
        with open(pooled_file, "r") as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    # Only index records with embeddings
                    if record.get("embedding"):
                        records.append(record)

        if not records:
            return 0

        # Get vector DB
        vector_db = get_vector_db()

        # Determine dimension
        dimension = len(records[0]["embedding"])

        # Create collection
        vector_db.create_collection(collection_name, dimension)

        # Index records
        indexed = vector_db.index_records(collection_name, records)

        return indexed

    @staticmethod
    def get_collections() -> List[str]:
        """
        Get list of collections.

        Returns:
            List of collection names
        """
        collections = set()

        try:
            collections.update(get_vector_db().list_collections())
        except Exception:
            pass

        for job_file in JOBS_DIR.glob("*.json"):
            with open(job_file, "r", encoding="utf-8") as f:
                job = json.load(f)

            collection_name = job.get("collection_name")
            if collection_name:
                collections.add(collection_name)
                continue

            job_id = job.get("job_id")
            if not job_id:
                continue

            pooled_file = RECORDS_DIR / job_id / "records_pooled.jsonl"
            if pooled_file.exists():
                collections.add(f"job_{job_id}")

        return sorted(collections)

