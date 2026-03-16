"""Smoke tests for end-to-end workflow."""

import json

from src.services.index_service import IndexService
from src.services.ragchunk_runner import RagchunkRunner
from src.services.search_service import SearchService
from src.settings import RECORDS_DIR


def test_smoke_pipeline_creates_embedded_and_pooled_records(tmp_path):
    """Smoke test the ingest -> embed -> pool pipeline using API mode."""
    fixture_dir = tmp_path / "fixture"
    fixture_dir.mkdir()
    (fixture_dir / "test.txt").write_text("This is a test file with some content.")

    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps({"embed": {"provider": "noop"}}))

    ingest_output = tmp_path / "records.jsonl"
    embed_output = tmp_path / "records_embedded.jsonl"
    pool_output = tmp_path / "records_pooled.jsonl"

    runner = RagchunkRunner(mode="api")

    ingest_count = runner.ingest(fixture_dir, ingest_output, config_path)
    embed_count = runner.embed(ingest_output, embed_output, config_path)
    pool_count = runner.pool(embed_output, pool_output, config_path)

    assert ingest_count > 0
    assert embed_count > 0
    assert pool_count > 0

    records = [json.loads(line) for line in pool_output.read_text().splitlines() if line.strip()]
    artifact_records = [record for record in records if record["kind"] == "artifact"]

    assert len(artifact_records) >= 1
    assert artifact_records[0]["metadata"]["child_count"] >= 1


def test_smoke_index_and_search_workflow():
    """Smoke test indexing pooled records into the in-memory vector DB."""
    job_id = "smoke-job"
    collection_name = "smoke_collection"
    job_dir = RECORDS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    pooled_file = job_dir / "records_pooled.jsonl"
    pooled_records = [
        {
            "kind": "chunk",
            "record_id": "chunk-1",
            "artifact_id": "artifact-1",
            "modality": "text",
            "text": "Test content",
            "embedding": [1.0, 0.0],
            "metadata": {"artifact_type": "file", "file_path": "fixture/test.txt"},
        },
        {
            "kind": "artifact",
            "record_id": "artifact-record-1",
            "artifact_id": "artifact-1",
            "modality": "text",
            "embedding": [1.0, 0.0],
            "metadata": {"artifact_type": "file", "child_count": 1, "file_path": "fixture/test.txt"},
        },
    ]
    pooled_file.write_text("\n".join(json.dumps(record) for record in pooled_records) + "\n")

    indexed_count = IndexService.index_job_records(job_id, collection_name)
    assert indexed_count == 2
    assert collection_name in IndexService.get_collections()

    results, explain = SearchService.search_with_vector(
        collection_name,
        [1.0, 0.0],
        top_k=5,
        model_id="noop-2",
        dimension=2,
    )
    assert len(results) >= 1
    assert results[0].artifact_id == "artifact-1"
    assert explain.collection_name == collection_name

