"""Job models."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel


class JobStatus(str, Enum):
    """Job status enum."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class SourceType(str, Enum):
    """Source type enum."""

    GIT = "git"
    URL = "url"
    LOCAL = "local"


class IngestJobRequest(BaseModel):
    """Request to create an ingest job."""

    source_type: SourceType
    source_location: str
    config_overrides: Optional[Dict[str, Any]] = None
    auto_index: bool = True
    collection_name: Optional[str] = None


class IngestJobResponse(BaseModel):
    """Response for ingest job creation."""

    job_id: str
    status: JobStatus
    created_at: datetime


class IngestJobStatus(BaseModel):
    """Ingest job status."""

    job_id: str
    status: JobStatus
    created_at: datetime
    updated_at: datetime
    progress: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    error_summary: Optional[str] = None
    logs: Optional[list[str]] = None
    collection_name: Optional[str] = None
    index_stats: Optional[Dict[str, Any]] = None

