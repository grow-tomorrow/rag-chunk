"""Tests for CLI."""

import json
import tempfile
from pathlib import Path

from typer.testing import CliRunner

from ragchunk.cli.main import app, load_config
from ragchunk.core.config import RagchunkConfig

runner = CliRunner()


def test_load_config_defaults():
    """Loading config without file returns defaults."""
    config = load_config(None)
    assert isinstance(config, RagchunkConfig)
    assert config.chunker.token_budget == 512


def test_load_config_from_json():
    """Loading config from JSON file works."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = Path(tmpdir) / "config.json"
        config_data = {"chunker": {"token_budget": 256}}
        config_path.write_text(json.dumps(config_data))

        config = load_config(str(config_path))
        assert config.chunker.token_budget == 256


def test_ingest_command():
    """Ingest command works."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create test files
        source_dir = Path(tmpdir) / "source"
        source_dir.mkdir()
        (source_dir / "test1.txt").write_text("Content 1")
        (source_dir / "test2.txt").write_text("Content 2")

        output_path = Path(tmpdir) / "output.jsonl"

        result = runner.invoke(
            app,
            ["ingest", "--source", str(source_dir), "--out", str(output_path)],
        )

        assert result.exit_code == 0
        assert output_path.exists()

        # Verify output
        with open(output_path, "r") as f:
            lines = f.readlines()
            assert len(lines) > 0
            for line in lines:
                record = json.loads(line)
                assert record["kind"] == "chunk"
                assert "record_id" in record
                assert "artifact_id" in record


def test_embed_command_with_noop_provider():
    """Embed command adds deterministic embeddings."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        input_path = tmp_path / "records.jsonl"
        output_path = tmp_path / "records_embedded.jsonl"
        config_path = tmp_path / "config.json"

        input_records = [
            {
                "kind": "chunk",
                "record_id": "chunk-1",
                "artifact_id": "artifact-1",
                "modality": "text",
                "text": "Hello world",
                "metadata": {},
            }
        ]
        input_path.write_text("\n".join(json.dumps(record) for record in input_records) + "\n")
        config_path.write_text(json.dumps({"embed": {"provider": "noop"}}))

        result = runner.invoke(
            app,
            ["embed", "--in", str(input_path), "--out", str(output_path), "--config", str(config_path)],
        )

        assert result.exit_code == 0
        records = [json.loads(line) for line in output_path.read_text().splitlines() if line.strip()]
        assert len(records) == 1
        assert len(records[0]["embedding"]) == 384
        assert records[0]["metadata"]["embed_model_id"] == "noop-384"


def test_pool_command_outputs_artifact_record():
    """Pool command emits an artifact record from embedded chunks."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        input_path = tmp_path / "records_embedded.jsonl"
        output_path = tmp_path / "records_pooled.jsonl"

        input_records = [
            {
                "kind": "chunk",
                "record_id": "chunk-1",
                "artifact_id": "artifact-1",
                "modality": "text",
                "text": "Alpha",
                "embedding": [1.0, 0.0],
                "metadata": {"embed_model_id": "noop-2"},
            },
            {
                "kind": "chunk",
                "record_id": "chunk-2",
                "artifact_id": "artifact-1",
                "modality": "text",
                "text": "Beta",
                "embedding": [0.0, 1.0],
                "metadata": {"embed_model_id": "noop-2"},
            },
        ]
        input_path.write_text("\n".join(json.dumps(record) for record in input_records) + "\n")

        result = runner.invoke(app, ["pool", "--in", str(input_path), "--out", str(output_path)])

        assert result.exit_code == 0
        records = [json.loads(line) for line in output_path.read_text().splitlines() if line.strip()]
        artifact_records = [record for record in records if record["kind"] == "artifact"]
        assert len(artifact_records) == 1
        assert artifact_records[0]["artifact_id"] == "artifact-1"
        assert artifact_records[0]["metadata"]["child_count"] == 2


def test_profile_init_command_generates_profile():
    """Profile init command writes a semantic profile file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo_root = Path(tmpdir) / "repo"
        output_path = repo_root / ".rag" / "semantic-profile.yaml"
        repo_root.mkdir()
        (repo_root / "package.json").write_text(
            json.dumps({"dependencies": {"react": "^18.0.0", "express": "^4.0.0"}})
        )

        result = runner.invoke(app, ["profile", "init", "--repo-root", str(repo_root)])

        assert result.exit_code == 0
        assert output_path.exists()
        assert "Repository type: mixed" in result.stdout

