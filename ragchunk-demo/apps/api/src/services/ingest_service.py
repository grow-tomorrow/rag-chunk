"""Ingest orchestration service."""

import json
import traceback
from datetime import datetime
from typing import Dict, Optional

from src.models.job import JobStatus
from src.services.job_manager import JobManager
from src.services.ragchunk_runner import RagchunkRunner
from src.services.source_service import SourceService
from src.settings import HOSTED_MODE, RECORDS_DIR


class IngestService:
    """Orchestrates ragchunk pipeline."""

    @staticmethod
    def run_ingest_job(
        job_id: str,
        source_type: str,
        source_location: str,
        config_overrides: Optional[Dict] = None,
        auto_index: bool = True,
        collection_name: Optional[str] = None,
    ):
        """
        Run ingest job in background.

        Args:
            job_id: Job ID
            source_type: Type of source
            source_location: Location of source
            config_overrides: Optional config overrides
            auto_index: Whether to automatically index after completion
            collection_name: Optional collection name (auto-generated if not provided)
        """
        start_time = datetime.utcnow()
        try:
            SourceService.validate_source_request(source_type, source_location)
            JobManager.update_job(job_id, status=JobStatus.RUNNING, log="Starting ingest job...")

            # Prepare source
            JobManager.update_job(job_id, log="Preparing source...")
            source_path, cleanup = SourceService.prepare_source(source_type, source_location)

            try:
                # Create output directory
                output_dir = RECORDS_DIR / job_id
                output_dir.mkdir(parents=True, exist_ok=True)

                # Create config file if overrides provided
                config_path = None
                if config_overrides:
                    config_path = output_dir / "config.json"
                    with open(config_path, "w") as f:
                        json.dump(config_overrides, f, indent=2)

                # Initialize runner
                runner = RagchunkRunner()

                # Run ragchunk ingest
                JobManager.update_job(job_id, log="Running ragchunk ingest...", progress={"stage": "ingest"})
                ingest_output = output_dir / "records.jsonl"

                def ingest_progress(msg):
                    JobManager.update_job(job_id, log=f"Ingest: {msg}")

                record_count = runner.ingest(
                    source_path, ingest_output, config_path, on_progress=ingest_progress
                )
                JobManager.update_job(
                    job_id,
                    log=f"Ingest completed: {ingest_output} ({record_count} records)",
                    progress={"stage": "embed"},
                )

                # Run ragchunk embed
                embed_output = output_dir / "records_embedded.jsonl"

                def embed_progress(msg):
                    JobManager.update_job(job_id, log=f"Embed: {msg}")

                record_count = runner.embed(
                    ingest_output, embed_output, config_path, on_progress=embed_progress
                )
                JobManager.update_job(
                    job_id,
                    log=f"Embed completed: {embed_output} ({record_count} records)",
                    progress={"stage": "pool"},
                )

                # Run ragchunk pool
                pool_output = output_dir / "records_pooled.jsonl"

                def pool_progress(msg):
                    JobManager.update_job(job_id, log=f"Pool: {msg}")

                record_count = runner.pool(
                    embed_output, pool_output, config_path, on_progress=pool_progress
                )

                JobManager.update_job(
                    job_id,
                    log=f"Pool completed: {pool_output} ({record_count} records)",
                    progress={"stage": "completed", "output_dir": str(output_dir)},
                )

                # Auto-index if requested
                final_collection_name = collection_name
                index_stats = None
                if auto_index:
                    JobManager.update_job(job_id, log="Auto-indexing records...", progress={"stage": "indexing"})
                    from src.services.index_service import IndexService

                    # Generate collection name if not provided
                    if not final_collection_name:
                        # Use job_id-based name or generate from source
                        from hashlib import md5
                        source_hash = md5(source_location.encode()).hexdigest()[:8]
                        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M")
                        final_collection_name = f"demo_{source_hash}_{timestamp}"

                    indexed_count = IndexService.index_job_records(job_id, final_collection_name)
                    index_stats = {
                        "collection_name": final_collection_name,
                        "indexed_count": indexed_count,
                        "total_records": record_count,
                        "dropped_count": record_count - indexed_count,
                    }
                    JobManager.update_job(
                        job_id,
                        log=f"Indexed {indexed_count} records into collection '{final_collection_name}'",
                        collection_name=final_collection_name,
                        index_stats=index_stats,
                    )

                # Generate report
                from src.services.report_service import ReportService

                ReportService.generate_report(job_id, output_dir, start_time, config_overrides, index_stats)

                JobManager.update_job(
                    job_id,
                    status=JobStatus.COMPLETED,
                    progress={"stage": "completed", "output_dir": str(output_dir)},
                )

            finally:
                # Cleanup source
                cleanup()

        except Exception as e:
            error_type = type(e).__name__
            error_message = str(e)
            error_summary = f"{error_type}: {error_message[:200]}"
            stack_trace = traceback.format_exc()
            log_message = f"Error: {error_summary}"
            if not HOSTED_MODE:
                log_message = f"{log_message}\n{stack_trace}"

            JobManager.update_job(
                job_id,
                status=JobStatus.FAILED,
                error=error_message,  # Keep for backward compatibility
                error_type=error_type,
                error_message=error_message,
                error_summary=error_summary,
                log=log_message,
            )

