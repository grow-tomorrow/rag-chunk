"""Evaluation runner."""

import json
from pathlib import Path
from typing import Dict, List, Optional

import typer

from ragchunk.core.types import Record
from ragchunk.eval.integrity import run_integrity_checks
from ragchunk.eval.retrieval import evaluate_retrieval


def load_records(records_path: str) -> List[Record]:
    """
    Load records from JSONL file.

    Args:
        records_path: Path to JSONL file

    Returns:
        List of Record objects
    """
    records = []
    with open(records_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(Record(**json.loads(line)))
    return records


def load_dataset(dataset_path: str) -> Dict:
    """
    Load evaluation dataset.

    Args:
        dataset_path: Path to dataset file (YAML or JSON)

    Returns:
        Dataset dict
    """
    path = Path(dataset_path)
    with open(path, "r") as f:
        if path.suffix == ".json":
            return json.load(f)
        else:
            # Try YAML
            try:
                import yaml

                return yaml.safe_load(f)
            except ImportError:
                raise typer.BadParameter("YAML support requires PyYAML. Use JSON dataset instead.")


def run_evaluations(dataset_path: str, records_path: str, output_path: Optional[str] = None) -> Dict:
    """
    Run all evaluations.

    Args:
        dataset_path: Path to evaluation dataset
        records_path: Path to records JSONL file
        output_path: Optional path to write results JSON

    Returns:
        Evaluation results dict
    """
    # Load records
    records = load_records(records_path)
    typer.echo(f"Loaded {len(records)} records")

    # Load dataset
    dataset = load_dataset(dataset_path)

    results = {}

    # Integrity checks
    if "integrity" in dataset or True:  # Always run integrity checks
        typer.echo("Running integrity checks...")
        integrity_results = run_integrity_checks(records)
        results["integrity"] = integrity_results
        typer.echo(f"  Markdown fences: {integrity_results['markdown_fences']}")
        typer.echo(f"  JSON parseable: {integrity_results['json_parseable']}")

    # Retrieval evaluation
    if "queries" in dataset:
        typer.echo("Running retrieval evaluation...")
        # Get artifact records with embeddings
        artifact_records = [
            r.model_dump(exclude_none=True)
            for r in records
            if r.kind == "artifact" and r.embedding
        ]
        # Also include chunk records with embeddings (for AST artifacts)
        chunk_records = [
            r.model_dump(exclude_none=True)
            for r in records
            if r.kind == "chunk" and r.embedding and r.metadata.get("parser_kind")
        ]
        all_records = artifact_records + chunk_records
        typer.echo(f"  Found {len(all_records)} records with embeddings ({len(artifact_records)} artifacts, {len(chunk_records)} AST chunks)")

        queries = dataset["queries"]
        k_values = dataset.get("k_values", [1, 5, 10])

        retrieval_results = evaluate_retrieval(queries, all_records, k_values)
        results["retrieval"] = retrieval_results
        typer.echo(f"  Recall@1: {retrieval_results.get('recall@1', 0):.3f}")
        typer.echo(f"  Recall@5: {retrieval_results.get('recall@5', 0):.3f}")
        typer.echo(f"  MRR: {retrieval_results.get('mrr', 0):.3f}")

    # Write results if output path provided
    if output_path:
        with open(output_path, "w") as f:
            json.dump(results, f, indent=2)
        typer.echo(f"Results written to {output_path}")

    return results

