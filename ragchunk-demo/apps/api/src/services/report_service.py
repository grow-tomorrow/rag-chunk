"""Report generation service."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import tiktoken


class ReportService:
    """Service for generating job reports."""

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Estimate token count for text."""
        try:
            enc = tiktoken.get_encoding("cl100k_base")
            return len(enc.encode(text))
        except Exception:
            # Fallback: rough estimate (4 chars per token)
            return len(text) // 4

    @staticmethod
    def generate_report(
        job_id: str,
        output_dir: Path,
        start_time: datetime,
        config_overrides: Optional[Dict[str, Any]] = None,
        index_stats: Optional[Dict[str, Any]] = None,
    ):
        """
        Generate a markdown report for a completed job.

        Args:
            job_id: Job ID
            output_dir: Output directory for the job
            start_time: Job start time
            config_overrides: Config overrides used
            index_stats: Indexing statistics
        """
        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        # Load pooled records for analysis
        pooled_file = output_dir / "records_pooled.jsonl"
        if not pooled_file.exists():
            return

        records = []
        chunks = []
        artifacts = []

        with open(pooled_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    records.append(record)
                    if record.get("kind") == "chunk":
                        chunks.append(record)
                    elif record.get("kind") == "artifact":
                        artifacts.append(record)

        # Analyze records
        artifact_types = {}
        languages = {}
        frameworks = {}
        chunk_sizes = []

        for record in records:
            metadata = record.get("metadata", {})
            artifact_type = record.get("artifact_type") or metadata.get("artifact_type")
            if artifact_type:
                artifact_types[artifact_type] = artifact_types.get(artifact_type, 0) + 1

            language = metadata.get("language")
            if language:
                languages[language] = languages.get(language, 0) + 1

            framework = metadata.get("framework")
            if framework:
                frameworks[framework] = frameworks.get(framework, 0) + 1

            # Analyze chunk sizes
            if record.get("kind") == "chunk":
                text = record.get("text", "")
                if text:
                    token_count = ReportService._estimate_tokens(text)
                    chunk_sizes.append((token_count, record))

        # Sort chunks by size
        chunk_sizes.sort(reverse=True, key=lambda x: x[0])
        top_chunks = chunk_sizes[:20]

        # Size buckets
        buckets = {"<256": 0, "256-512": 0, "512-1024": 0, ">1024": 0}
        for token_count, _ in chunk_sizes:
            if token_count < 256:
                buckets["<256"] += 1
            elif token_count < 512:
                buckets["256-512"] += 1
            elif token_count < 1024:
                buckets["512-1024"] += 1
            else:
                buckets[">1024"] += 1

        # Generate markdown report
        report_lines = [
            "# Ragchunk Job Report",
            "",
            f"**Job ID:** `{job_id}`",
            f"**Started:** {start_time.isoformat()}",
            f"**Completed:** {end_time.isoformat()}",
            f"**Duration:** {duration:.2f} seconds",
            "",
            "## Configuration",
            "",
        ]

        if config_overrides:
            report_lines.append("### Config Overrides")
            report_lines.append("```json")
            report_lines.append(json.dumps(config_overrides, indent=2))
            report_lines.append("```")
            report_lines.append("")

            # Extract key config values
            embed_config = config_overrides.get("embed", {})
            chunker_config = config_overrides.get("chunker", {})
            pooling_config = config_overrides.get("pooling", {})

            report_lines.append("### Key Settings")
            report_lines.append("")
            if embed_config:
                provider = embed_config.get("provider", "sentence-transformers")
                model_id = embed_config.get("model_id", "all-MiniLM-L6-v2")
                report_lines.append(f"- **Embedding Provider:** {provider}")
                report_lines.append(f"- **Embedding Model:** {model_id}")
            if chunker_config:
                token_budget = chunker_config.get("token_budget", 512)
                overlap = chunker_config.get("overlap", 50)
                report_lines.append(f"- **Token Budget:** {token_budget}")
                report_lines.append(f"- **Overlap:** {overlap}")
            if pooling_config:
                strategy = pooling_config.get("strategy", "mean")
                report_lines.append(f"- **Pooling Strategy:** {strategy}")
            report_lines.append("")

        report_lines.extend([
            "## Statistics",
            "",
            f"- **Total Records:** {len(records)}",
            f"- **Chunks:** {len(chunks)}",
            f"- **Artifacts:** {len(artifacts)}",
            "",
        ])

        if artifact_types:
            report_lines.append("### By Artifact Type")
            report_lines.append("")
            for artifact_type, count in sorted(artifact_types.items(), key=lambda x: -x[1]):
                report_lines.append(f"- `{artifact_type}`: {count}")
            report_lines.append("")

        if languages:
            report_lines.append("### By Language")
            report_lines.append("")
            for language, count in sorted(languages.items(), key=lambda x: -x[1]):
                report_lines.append(f"- `{language}`: {count}")
            report_lines.append("")

        if frameworks:
            report_lines.append("### By Framework")
            report_lines.append("")
            for framework, count in sorted(frameworks.items(), key=lambda x: -x[1]):
                report_lines.append(f"- `{framework}`: {count}")
            report_lines.append("")

        report_lines.extend([
            "## Chunk Size Distribution",
            "",
        ])

        for bucket, count in buckets.items():
            report_lines.append(f"- **{bucket} tokens:** {count}")

        report_lines.append("")
        report_lines.append("### Top 20 Largest Chunks")
        report_lines.append("")

        for i, (token_count, record) in enumerate(top_chunks, 1):
            artifact_id = record.get("artifact_id", "unknown")
            file_path = record.get("metadata", {}).get("file_path", "unknown")
            preview = record.get("text", "")[:100].replace("\n", " ")
            report_lines.append(
                f"{i}. **{token_count} tokens** - `{artifact_id}` ({file_path})"
            )
            report_lines.append(f"   Preview: {preview}...")
            report_lines.append("")

        if index_stats:
            report_lines.extend([
                "## Indexing",
                "",
                f"- **Collection Name:** `{index_stats.get('collection_name', 'N/A')}`",
                f"- **Records Indexed:** {index_stats.get('indexed_count', 0)}",
                f"- **Total Records:** {index_stats.get('total_records', 0)}",
                f"- **Dropped (no embedding):** {index_stats.get('dropped_count', 0)}",
                "",
            ])

        # Write report
        report_file = output_dir / "report.md"
        with open(report_file, "w", encoding="utf-8") as f:
            f.write("\n".join(report_lines))
