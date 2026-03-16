"""CLI interface for ragchunk."""

import json
from pathlib import Path
from typing import Optional

import typer
from pydantic import ValidationError

from ragchunk.core.config import RagchunkConfig
from ragchunk.core.pipeline import artifacts_to_chunks, chunks_to_records
from ragchunk.core.types import Record, SourceRef
from ragchunk.chunk.json_atomic import JsonAtomicChunker
from ragchunk.chunk.markdown_fences import MarkdownFenceChunker
from ragchunk.chunk.token_budget import TokenBudgetChunker
from ragchunk.extract.filesystem import FilesystemExtractor
from ragchunk.out.writers import write_jsonl

app = typer.Typer(help="ragchunk - Deterministic RAG ingestion and artifact pooling")

# Import profile CLI
try:
    from ragchunk.cli.profile import app as profile_app

    app.add_typer(profile_app, name="profile", help="Semantic profile management")
except (ImportError, AttributeError):
    # Profile CLI not available
    pass


def load_config(config_path: Optional[str]) -> RagchunkConfig:
    """
    Load configuration from file or use defaults.

    Args:
        config_path: Path to config file (YAML or JSON)

    Returns:
        Configuration object
    """
    if config_path and Path(config_path).exists():
        with open(config_path, "r") as f:
            if config_path.endswith(".json"):
                data = json.load(f)
            else:
                # Try YAML
                try:
                    import yaml

                    data = yaml.safe_load(f)
                except ImportError:
                    raise typer.BadParameter("YAML support requires PyYAML. Use JSON config instead.")
        try:
            return RagchunkConfig(**data)
        except ValidationError as e:
            raise typer.BadParameter(f"Invalid config: {e}")
    return RagchunkConfig()


def get_chunker(config: RagchunkConfig):
    """Get appropriate chunker based on config."""
    # For now, use token budget chunker
    # In future, could select based on artifact type
    return TokenBudgetChunker(config.chunker)


@app.command()
def ingest(
    source: str = typer.Option(..., "--source", "-s", help="Source directory or file"),
    out: str = typer.Option(..., "--out", "-o", help="Output JSONL file path"),
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Config file path"),
):
    """Ingest source files into chunk records."""
    config_obj = load_config(config)

    # Create extractor
    extractor = FilesystemExtractor(
        ignore_config=config_obj.ignore, ast_config=config_obj.ast
    )

    # Create source ref
    source_ref = SourceRef(path=source)

    # Extract artifacts
    artifacts = list(extractor.extract(source_ref))
    typer.echo(f"Extracted {len(artifacts)} artifacts")

    # Chunk artifacts
    chunker = get_chunker(config_obj)
    chunks = list(artifacts_to_chunks(artifacts, chunker))
    typer.echo(f"Created {len(chunks)} chunks")

    # Convert to records
    records = chunks_to_records(chunks, config_obj)

    # Write records
    written = write_jsonl(records, out, idempotent=False)
    typer.echo(f"Wrote {written} records to {out}")


@app.command()
def embed(
    in_file: str = typer.Option(..., "--in", "-i", help="Input JSONL file"),
    out: str = typer.Option(..., "--out", "-o", help="Output JSONL file"),
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Config file path"),
):
    """Add embeddings to chunk records."""
    import json

    config_obj = load_config(config)

    # Load provider
    if config_obj.embed.provider == "noop":
        from ragchunk.embed.noop_provider import NoopEmbeddingProvider

        provider = NoopEmbeddingProvider()
    elif config_obj.embed.provider == "sentence-transformers":
        from ragchunk.embed.st_provider import SentenceTransformersProvider

        model_name = config_obj.embed.model_id or "all-MiniLM-L6-v2"
        provider = SentenceTransformersProvider(model_name=model_name)
    else:
        raise typer.BadParameter(f"Unknown provider: {config_obj.embed.provider}")

    # Read input records
    records = []
    with open(in_file, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))

    typer.echo(f"Loaded {len(records)} records")

    # Filter to text chunk records
    text_chunks = [
        r for r in records if r.get("kind") == "chunk" and r.get("modality") == "text" and r.get("text")
    ]
    typer.echo(f"Found {len(text_chunks)} text chunks to embed")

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
    output_path = Path(out)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    typer.echo(f"Wrote {len(records)} records with embeddings to {out}")


@app.command()
def pool(
    in_file: str = typer.Option(..., "--in", "-i", help="Input JSONL file"),
    out: str = typer.Option(..., "--out", "-o", help="Output JSONL file"),
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Config file path"),
):
    """Pool chunk embeddings into artifact records."""
    config_obj = load_config(config)

    # Load pooling strategy
    if config_obj.pooling.strategy == "mean":
        from ragchunk.pool.artifact_mean import ArtifactMeanPooling

        strategy = ArtifactMeanPooling(strategy_version=config_obj.pooling.strategy_version)
    elif config_obj.pooling.strategy == "weighted":
        from ragchunk.pool.weighted import WeightedPooling

        strategy = WeightedPooling(
            strategy_version=config_obj.pooling.strategy_version,
            weights=config_obj.pooling.weights,
        )
    else:
        raise typer.BadParameter(f"Unknown pooling strategy: {config_obj.pooling.strategy}")

    # Read input records
    records = []
    with open(in_file, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))

    typer.echo(f"Loaded {len(records)} records")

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

    typer.echo(f"Found {len(chunks_by_artifact)} artifacts to pool")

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
    output_path = Path(out)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        for record in output_records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    typer.echo(f"Wrote {len(output_records)} records ({len(artifact_records)} artifact records) to {out}")


@app.command()
def eval(
    dataset: str = typer.Option(..., "--dataset", "-d", help="Evaluation dataset file"),
    records: str = typer.Option(..., "--records", "-r", help="Records JSONL file"),
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Config file path"),
    out: Optional[str] = typer.Option(None, "--out", "-o", help="Output results JSON file"),
):
    """Run evaluations on records."""
    from ragchunk.eval.runner import run_evaluations

    run_evaluations(dataset, records, output_path=out)


if __name__ == "__main__":
    app()

