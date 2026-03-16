"""Ragchunk execution abstraction with API and CLI modes."""

import json
import os
import subprocess
from pathlib import Path
from typing import Callable, Optional


class RagchunkRunner:
    """
    Abstraction over ragchunk execution.
    Supports API mode (direct Python calls) and CLI mode (subprocess).
    """

    def __init__(self, mode: Optional[str] = None):
        """
        Initialize runner.

        Args:
            mode: Execution mode - "api" or "cli". Defaults to RAGCHUNK_RUN_MODE env var or "api".
        """
        self.mode = mode or os.getenv("RAGCHUNK_RUN_MODE", "api")
        if self.mode not in ("api", "cli"):
            raise ValueError(f"Invalid mode: {self.mode}. Must be 'api' or 'cli'")

    def ingest(
        self,
        source_path: Path,
        output_path: Path,
        config_path: Optional[Path] = None,
        on_progress: Optional[Callable] = None,
    ) -> int:
        """
        Run ingest stage.

        Args:
            source_path: Path to source directory or file
            output_path: Path to output JSONL file
            config_path: Optional path to config file
            on_progress: Optional callback for progress updates

        Returns:
            Number of records written
        """
        if self.mode == "api":
            return self._ingest_api(source_path, output_path, config_path, on_progress)
        return self._ingest_cli(source_path, output_path, config_path, on_progress)

    def embed(
        self,
        input_path: Path,
        output_path: Path,
        config_path: Optional[Path] = None,
        on_progress: Optional[Callable] = None,
    ) -> int:
        """
        Run embed stage.

        Args:
            input_path: Path to input JSONL file
            output_path: Path to output JSONL file
            config_path: Optional path to config file
            on_progress: Optional callback for progress updates

        Returns:
            Number of records written
        """
        if self.mode == "api":
            return self._embed_api(input_path, output_path, config_path, on_progress)
        return self._embed_cli(input_path, output_path, config_path, on_progress)

    def pool(
        self,
        input_path: Path,
        output_path: Path,
        config_path: Optional[Path] = None,
        on_progress: Optional[Callable] = None,
    ) -> int:
        """
        Run pool stage.

        Args:
            input_path: Path to input JSONL file
            output_path: Path to output JSONL file
            config_path: Optional path to config file
            on_progress: Optional callback for progress updates

        Returns:
            Number of records written
        """
        if self.mode == "api":
            return self._pool_api(input_path, output_path, config_path, on_progress)
        return self._pool_cli(input_path, output_path, config_path, on_progress)

    def _load_config(self, config_path: Optional[Path]):
        """Load configuration from file or use defaults."""
        try:
            from ragchunk.core.config import RagchunkConfig
            from pydantic import ValidationError
        except ImportError as e:
            raise ImportError(
                f"ragchunk library not available. Install with: pip install ragchunk[embed]. Error: {e}"
            )

        if config_path and config_path.exists():
            with open(config_path, "r") as f:
                if config_path.suffix == ".json":
                    data = json.load(f)
                else:
                    # Try YAML
                    try:
                        import yaml

                        data = yaml.safe_load(f)
                    except ImportError:
                        raise ValueError("YAML support requires PyYAML. Use JSON config instead.")
            try:
                return RagchunkConfig(**data)
            except ValidationError as e:
                raise ValueError(f"Invalid config: {e}")
        return RagchunkConfig()

    def _ingest_api(
        self,
        source_path: Path,
        output_path: Path,
        config_path: Optional[Path],
        on_progress: Optional[Callable],
    ) -> int:
        """Run ingest using Python API."""
        try:
            from ragchunk.core.config import RagchunkConfig
            from ragchunk.core.pipeline import artifacts_to_chunks, chunks_to_records
            from ragchunk.core.types import SourceRef
            from ragchunk.chunk.token_budget import TokenBudgetChunker
            from ragchunk.extract.filesystem import FilesystemExtractor
            from ragchunk.out.writers import write_jsonl
        except ImportError as e:
            raise ImportError(
                f"ragchunk library not available. Install with: pip install ragchunk[embed]. Error: {e}"
            )

        config_obj = self._load_config(config_path)

        if on_progress:
            on_progress("Creating extractor...")

        # Create extractor
        extractor = FilesystemExtractor(
            ignore_config=config_obj.ignore, ast_config=config_obj.ast
        )

        # Create source ref
        source_ref = SourceRef(path=str(source_path))

        # Extract artifacts
        if on_progress:
            on_progress("Extracting artifacts...")
        artifacts = list(extractor.extract(source_ref))

        # Chunk artifacts
        if on_progress:
            on_progress(f"Chunking {len(artifacts)} artifacts...")
        chunker = TokenBudgetChunker(config_obj.chunker)
        chunks = list(artifacts_to_chunks(artifacts, chunker))

        # Convert to records
        if on_progress:
            on_progress(f"Converting {len(chunks)} chunks to records...")
        records = chunks_to_records(chunks, config_obj)

        # Write records
        if on_progress:
            on_progress(f"Writing records to {output_path}...")
        written = write_jsonl(records, str(output_path), idempotent=False)

        return written

    def _embed_api(
        self,
        input_path: Path,
        output_path: Path,
        config_path: Optional[Path],
        on_progress: Optional[Callable],
    ) -> int:
        """Run embed using Python API."""
        try:
            from ragchunk.embed.noop_provider import NoopEmbeddingProvider
            from ragchunk.embed.st_provider import SentenceTransformersProvider
        except ImportError as e:
            raise ImportError(
                f"ragchunk library not available. Install with: pip install ragchunk[embed]. Error: {e}"
            )

        config_obj = self._load_config(config_path)

        # Load provider
        if config_obj.embed.provider == "noop":
            provider = NoopEmbeddingProvider()
        elif config_obj.embed.provider == "sentence-transformers":
            model_name = config_obj.embed.model_id or "all-MiniLM-L6-v2"
            provider = SentenceTransformersProvider(model_name=model_name)
        else:
            raise ValueError(f"Unknown provider: {config_obj.embed.provider}")

        # Read input records
        if on_progress:
            on_progress(f"Loading records from {input_path}...")
        records = []
        with open(input_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))

        # Filter to text chunk records
        text_chunks = [
            r
            for r in records
            if r.get("kind") == "chunk"
            and r.get("modality") == "text"
            and r.get("text")
        ]

        if on_progress:
            on_progress(f"Embedding {len(text_chunks)} text chunks...")

        # Embed in batches
        texts = [r["text"] for r in text_chunks]
        embeddings = provider.embed_texts(texts)

        # Attach embeddings
        embedding_map = {r["record_id"]: emb for r, emb in zip(text_chunks, embeddings)}
        for record in records:
            if record["record_id"] in embedding_map:
                record["embedding"] = embedding_map[record["record_id"]]
                record["metadata"] = record.get("metadata", {})
                record["metadata"]["embed_model_id"] = provider.model_id()

        # Write output
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if on_progress:
            on_progress(f"Writing {len(records)} records with embeddings to {output_path}...")
        with open(output_path, "w", encoding="utf-8") as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        return len(records)

    def _pool_api(
        self,
        input_path: Path,
        output_path: Path,
        config_path: Optional[Path],
        on_progress: Optional[Callable],
    ) -> int:
        """Run pool using Python API."""
        try:
            from ragchunk.core.types import Record
            from ragchunk.pool.artifact_mean import ArtifactMeanPooling
            from ragchunk.pool.weighted import WeightedPooling
        except ImportError as e:
            raise ImportError(
                f"ragchunk library not available. Install with: pip install ragchunk[embed]. Error: {e}"
            )

        config_obj = self._load_config(config_path)

        # Load pooling strategy
        if config_obj.pooling.strategy == "mean":
            strategy = ArtifactMeanPooling(strategy_version=config_obj.pooling.strategy_version)
        elif config_obj.pooling.strategy == "weighted":
            strategy = WeightedPooling(
                strategy_version=config_obj.pooling.strategy_version,
                weights=config_obj.pooling.weights,
            )
        else:
            raise ValueError(f"Unknown pooling strategy: {config_obj.pooling.strategy}")

        # Read input records
        if on_progress:
            on_progress(f"Loading records from {input_path}...")
        records = []
        with open(input_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))

        # Group chunk records by artifact_id
        chunks_by_artifact: dict[str, list[dict]] = {}
        other_records = []

        for record in records:
            if record.get("kind") == "chunk" and record.get("embedding"):
                artifact_id = record["artifact_id"]
                if artifact_id not in chunks_by_artifact:
                    chunks_by_artifact[artifact_id] = []
                chunks_by_artifact[artifact_id].append(record)
            else:
                other_records.append(record)

        if on_progress:
            on_progress(f"Pooling {len(chunks_by_artifact)} artifacts...")

        # Pool each artifact
        artifact_records = []
        for artifact_id, chunk_records in chunks_by_artifact.items():
            # Convert to Record objects
            chunk_record_objs = [Record(**r) for r in chunk_records]
            artifact_record = strategy.pool(chunk_record_objs)
            artifact_records.append(artifact_record.model_dump(exclude_none=True))

        # Combine output
        output_records = other_records + artifact_records

        # Write output
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if on_progress:
            on_progress(
                f"Writing {len(output_records)} records ({len(artifact_records)} artifact records) to {output_path}..."
            )
        with open(output_path, "w", encoding="utf-8") as f:
            for record in output_records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        return len(output_records)

    def _ingest_cli(
        self,
        source_path: Path,
        output_path: Path,
        config_path: Optional[Path],
        on_progress: Optional[Callable],
    ) -> int:
        """Run ingest using CLI subprocess."""
        cmd = [
            "python",
            "-m",
            "ragchunk.cli.main",
            "ingest",
            "--source",
            str(source_path),
            "--out",
            str(output_path),
        ]
        if config_path:
            cmd.extend(["--config", str(config_path)])

        if on_progress:
            on_progress(f"Running: {' '.join(cmd)}")

        result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(source_path.parent))
        if result.returncode != 0:
            raise Exception(f"Ingest failed: {result.stderr}")

        # Count records written (approximate - read output file)
        if output_path.exists():
            with open(output_path, "r") as f:
                return sum(1 for line in f if line.strip())
        return 0

    def _embed_cli(
        self,
        input_path: Path,
        output_path: Path,
        config_path: Optional[Path],
        on_progress: Optional[Callable],
    ) -> int:
        """Run embed using CLI subprocess."""
        cmd = [
            "python",
            "-m",
            "ragchunk.cli.main",
            "embed",
            "--in",
            str(input_path),
            "--out",
            str(output_path),
        ]
        if config_path:
            cmd.extend(["--config", str(config_path)])

        if on_progress:
            on_progress(f"Running: {' '.join(cmd)}")

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"Embed failed: {result.stderr}")

        # Count records written
        if output_path.exists():
            with open(output_path, "r") as f:
                return sum(1 for line in f if line.strip())
        return 0

    def _pool_cli(
        self,
        input_path: Path,
        output_path: Path,
        config_path: Optional[Path],
        on_progress: Optional[Callable],
    ) -> int:
        """Run pool using CLI subprocess."""
        cmd = [
            "python",
            "-m",
            "ragchunk.cli.main",
            "pool",
            "--in",
            str(input_path),
            "--out",
            str(output_path),
        ]
        if config_path:
            cmd.extend(["--config", str(config_path)])

        if on_progress:
            on_progress(f"Running: {' '.join(cmd)}")

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"Pool failed: {result.stderr}")

        # Count records written
        if output_path.exists():
            with open(output_path, "r") as f:
                return sum(1 for line in f if line.strip())
        return 0
