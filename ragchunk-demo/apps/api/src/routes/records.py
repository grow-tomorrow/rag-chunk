"""Record endpoints."""

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from src.settings import RECORDS_DIR

router = APIRouter()


@router.get("/{record_id}")
async def get_record(record_id: str):
    """Get record by ID."""
    # Search for record in all job directories
    for job_dir in RECORDS_DIR.iterdir():
        if not job_dir.is_dir():
            continue

        for jsonl_file in job_dir.glob("*.jsonl"):
            with open(jsonl_file, "r") as f:
                for line in f:
                    if line.strip():
                        record = json.loads(line)
                        if record.get("record_id") == record_id:
                            return record

    raise HTTPException(status_code=404, detail="Record not found")


@router.get("/artifacts/{artifact_id}")
async def get_artifact(artifact_id: str):
    """Get artifact with chunks and provenance."""
    # Find artifact record
    artifact_record = None
    chunk_records = []

    for job_dir in RECORDS_DIR.iterdir():
        if not job_dir.is_dir():
            continue

        for jsonl_file in job_dir.glob("*.jsonl"):
            with open(jsonl_file, "r") as f:
                for line in f:
                    if line.strip():
                        record = json.loads(line)
                        if record.get("artifact_id") == artifact_id:
                            if record.get("kind") == "artifact":
                                artifact_record = record
                            elif record.get("kind") == "chunk":
                                chunk_records.append(record)

    if not artifact_record:
        raise HTTPException(status_code=404, detail="Artifact not found")

    # Get child records if provenance exists
    child_records = []
    if artifact_record.get("metadata", {}).get("child_record_ids"):
        child_ids = artifact_record["metadata"]["child_record_ids"]
        for job_dir in RECORDS_DIR.iterdir():
            if not job_dir.is_dir():
                continue
            for jsonl_file in job_dir.glob("*.jsonl"):
                with open(jsonl_file, "r") as f:
                    for line in f:
                        if line.strip():
                            record = json.loads(line)
                            if record.get("record_id") in child_ids:
                                child_records.append(record)

    return {
        "artifact": artifact_record,
        "chunks": chunk_records,
        "child_records": child_records,
    }


@router.get("/{job_id}/report.md")
async def get_report(job_id: str):
    """Get job report markdown file."""
    report_file = RECORDS_DIR / job_id / "report.md"
    if not report_file.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(report_file, media_type="text/markdown")

