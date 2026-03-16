"""Ingest endpoints."""

from fastapi import APIRouter, BackgroundTasks, HTTPException

from src.models.job import IngestJobRequest, IngestJobResponse, IngestJobStatus
from src.services.ingest_service import IngestService
from src.services.job_manager import JobManager
from src.services.source_service import SourceService

router = APIRouter()


@router.post("/jobs", response_model=IngestJobResponse)
async def create_ingest_job(request: IngestJobRequest, background_tasks: BackgroundTasks):
    """Create a new ingest job."""
    try:
        SourceService.validate_source_request(request.source_type.value, request.source_location)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    job_id = JobManager.create_job(
        source_type=request.source_type.value,
        source_location=request.source_location,
        config_overrides=request.config_overrides,
        auto_index=request.auto_index,
        collection_name=request.collection_name,
    )

    # Start job in background
    background_tasks.add_task(
        IngestService.run_ingest_job,
        job_id,
        request.source_type.value,
        request.source_location,
        request.config_overrides,
        request.auto_index,
        request.collection_name,
    )

    job = JobManager.get_job(job_id)
    return IngestJobResponse(
        job_id=job_id,
        status=job["status"],
        created_at=job["created_at"],
    )


@router.get("/jobs/{job_id}", response_model=IngestJobStatus)
async def get_ingest_job(job_id: str):
    """Get ingest job status."""
    job = JobManager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return IngestJobStatus(**job)


@router.get("/presets")
async def get_preset_sources():
    """Get preset source configurations."""
    return SourceService.get_preset_sources()


@router.get("/capabilities")
async def get_ingest_capabilities():
    """Get ingest capabilities for the current deployment mode."""
    return SourceService.get_capabilities()

