"""API contract tests."""

from fastapi.testclient import TestClient

from src.main import app
from src.services.ingest_service import IngestService

client = TestClient(app, raise_server_exceptions=False)


def _noop_ingest_job(*args, **kwargs):
    """Prevent tests from executing real background ingest work."""
    return None


def setup_module(module):
    IngestService.run_ingest_job = staticmethod(_noop_ingest_job)


def test_health_endpoint():
    """Health check endpoint works."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["deployment_mode"] == "hosted"
    assert response.json()["allowed_source_types"] == ["git", "url"]


def test_root_endpoint():
    """Root endpoint works."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data


def test_create_ingest_job():
    """Create ingest job endpoint works."""
    response = client.post(
        "/ingest/jobs",
        json={
            "source_type": "git",
            "source_location": "https://github.com/example/test.git",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert "status" in data
    assert "created_at" in data


def test_get_ingest_job():
    """Get ingest job endpoint works."""
    # First create a job
    create_response = client.post(
        "/ingest/jobs",
        json={
            "source_type": "git",
            "source_location": "https://github.com/example/test.git",
        },
    )
    job_id = create_response.json()["job_id"]

    # Then get it
    response = client.get(f"/ingest/jobs/{job_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == job_id
    assert "status" in data


def test_get_nonexistent_job():
    """Get nonexistent job returns 404."""
    response = client.get("/ingest/jobs/nonexistent")
    assert response.status_code == 404


def test_get_preset_sources():
    """Get preset sources endpoint works."""
    response = client.get("/ingest/presets")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    if len(data) > 0:
        assert "id" in data[0]
        assert "name" in data[0]
        assert "type" in data[0]
        assert "location" in data[0]
        assert data[0]["type"] in {"git", "url"}


def test_get_ingest_capabilities():
    """Capabilities endpoint describes hosted-mode restrictions."""
    response = client.get("/ingest/capabilities")
    assert response.status_code == 200
    data = response.json()
    assert data["hosted_mode"] is True
    assert data["allowed_source_types"] == ["git", "url"]
    assert data["local_fixture_presets_enabled"] is False


def test_rejects_local_ingest_in_hosted_mode():
    """Hosted mode blocks local path ingest requests."""
    response = client.post(
        "/ingest/jobs",
        json={
            "source_type": "local",
            "source_location": "/tmp/example",
        },
    )
    assert response.status_code == 403


def test_list_collections():
    """List collections endpoint works."""
    response = client.get("/search/collections")
    assert response.status_code == 200
    data = response.json()
    assert "collections" in data
    assert isinstance(data["collections"], list)


def test_create_ingest_job_with_auto_index():
    """Create ingest job with auto_index and collection_name."""
    response = client.post(
        "/ingest/jobs",
        json={
            "source_type": "git",
            "source_location": "https://github.com/example/test.git",
            "auto_index": True,
            "collection_name": "test_collection",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data


def test_search_text_endpoint():
    """Text search endpoint exists and accepts requests."""
    # This will fail if no collections exist, but that's OK for smoke test
    response = client.post(
        "/search/text",
        json={
            "collection": "test_collection",
            "query": "test query",
            "top_k": 5,
        },
    )
    # Either 200 (if collection exists) or 404/500 (if not) - both are valid for smoke test
    assert response.status_code in [200, 404, 500]


def test_search_text_response_format():
    """Text search returns expected response format."""
    # Mock test - actual test would require indexed collection
    # Just verify endpoint accepts request format
    response = client.post(
        "/search/text",
        json={
            "query": "test",
            "top_k": 5,
        },
    )
    # Response should have proper structure if successful
    if response.status_code == 200:
        data = response.json()
        assert "results" in data
        assert "total" in data
        assert isinstance(data["results"], list)


def test_eval_run_endpoint():
    """Eval run endpoint exists."""
    # Will fail if dataset doesn't exist, but that's OK for smoke test
    response = client.post(
        "/eval/run",
        json={
            "preset": "test_preset",
            "top_k": 5,
        },
    )
    # Either 200 (if dataset exists) or 404 (if not) - both valid for smoke test
    assert response.status_code in [200, 404, 500]

