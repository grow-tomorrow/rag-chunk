"""Job management service."""

import json
import uuid
from datetime import datetime
from typing import Dict, Optional

from src.models.job import JobStatus
from src.settings import JOBS_DIR


class JobManager:
    """Manages ingest jobs."""

    @staticmethod
    def create_job(
        source_type: str,
        source_location: str,
        config_overrides: Optional[Dict] = None,
        auto_index: bool = True,
        collection_name: Optional[str] = None,
    ) -> str:
        """
        Create a new ingest job.

        Args:
            source_type: Type of source (git/url)
            source_location: Location of source
            config_overrides: Optional config overrides
            auto_index: Whether to automatically index after completion
            collection_name: Optional collection name (auto-generated if not provided)

        Returns:
            Job ID
        """
        job_id = str(uuid.uuid4())
        job_data = {
            "job_id": job_id,
            "status": JobStatus.PENDING.value,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "source_type": source_type,
            "source_location": source_location,
            "config_overrides": config_overrides or {},
            "auto_index": auto_index,
            "collection_name": collection_name,
            "progress": {},
            "logs": [],
        }

        job_file = JOBS_DIR / f"{job_id}.json"
        with open(job_file, "w") as f:
            json.dump(job_data, f, indent=2)

        return job_id

    @staticmethod
    def get_job(job_id: str) -> Optional[Dict]:
        """
        Get job by ID.

        Args:
            job_id: Job ID

        Returns:
            Job data or None
        """
        job_file = JOBS_DIR / f"{job_id}.json"
        if not job_file.exists():
            return None

        with open(job_file, "r") as f:
            return json.load(f)

    @staticmethod
    def update_job(
        job_id: str,
        status: Optional[JobStatus] = None,
        progress: Optional[Dict] = None,
        error: Optional[str] = None,
        error_type: Optional[str] = None,
        error_message: Optional[str] = None,
        error_summary: Optional[str] = None,
        log: Optional[str] = None,
        collection_name: Optional[str] = None,
        index_stats: Optional[Dict] = None,
    ):
        """
        Update job status.

        Args:
            job_id: Job ID
            status: New status
            progress: Progress data
            error: Error message (deprecated, use error_message)
            error_type: Error type/class name
            error_message: Full error message
            error_summary: Short error summary
            log: Log message to append
            collection_name: Collection name after indexing
            index_stats: Indexing statistics
        """
        job_file = JOBS_DIR / f"{job_id}.json"
        if not job_file.exists():
            return

        with open(job_file, "r") as f:
            job_data = json.load(f)

        if status:
            job_data["status"] = status.value
        if progress is not None:
            job_data["progress"] = progress
        if error:
            job_data["error"] = error
        if error_type:
            job_data["error_type"] = error_type
        if error_message:
            job_data["error_message"] = error_message
        if error_summary:
            job_data["error_summary"] = error_summary
        if log:
            job_data["logs"] = job_data.get("logs", []) + [log]
        if collection_name:
            job_data["collection_name"] = collection_name
        if index_stats is not None:
            job_data["index_stats"] = index_stats

        job_data["updated_at"] = datetime.utcnow().isoformat()

        with open(job_file, "w") as f:
            json.dump(job_data, f, indent=2)

