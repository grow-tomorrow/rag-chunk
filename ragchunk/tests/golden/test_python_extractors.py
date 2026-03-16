"""Golden tests for Python extractors (FastAPI)."""

from pathlib import Path

import pytest

from ragchunk.core.types import SourceRef
from ragchunk.extract.cst.registry import _register_default_cst_extractors, cst_extractor_registry


@pytest.fixture
def fastapi_fixture():
    """Load FastAPI fixture."""
    fixture_path = Path(__file__).parent.parent / "fixtures" / "ast" / "fastapi_app.py"
    with open(fixture_path, "r", encoding="utf-8") as f:
        return f.read()


def test_fastapi_extractor_golden(fastapi_fixture):
    """Golden test for FastAPI extractor."""
    _register_default_cst_extractors()
    extractor = cst_extractor_registry.get("fastapi_v3")
    
    file_path = "tests/fixtures/ast/fastapi_app.py"
    source_ref = SourceRef(path=file_path, version="1.0", logical_id="test")
    parser_metadata = {"parser_kind": "cst", "grammar_version": "1.0"}
    
    artifacts = list(extractor.extract_from_file(
        source_ref=source_ref,
        file_path=file_path,
        content=fastapi_fixture,
        parser_metadata=parser_metadata,
    ))
    
    # Assert artifact count
    assert len(artifacts) >= 4, f"Expected at least 4 routes, got {len(artifacts)}"
    
    # Assert artifact types
    artifact_types = [art.artifact_type for art in artifacts]
    assert all(at == "route" for at in artifact_types), \
        f"All artifacts should be route, got {set(artifact_types)}"
    
    # Assert signatures
    signatures = [art.metadata["signature"] for art in artifacts]
    expected_signatures = {"GET:/api/users", "GET:/api/users/{user_id}", "POST:/api/users", "GET:/api/products"}
    assert set(signatures) == expected_signatures, \
        f"Expected signatures {expected_signatures}, got {set(signatures)}"
    
    # Assert line ranges are valid
    for artifact in artifacts:
        start_line = artifact.metadata["start_line"]
        end_line = artifact.metadata["end_line"]
        assert start_line <= end_line, f"Invalid line range: {start_line} > {end_line}"
        assert start_line >= 1, f"Start line must be >= 1, got {start_line}"
        assert end_line <= len(fastapi_fixture.split("\n")), \
            f"End line {end_line} exceeds file length"
    
    # Assert confidence ordering (all should be high confidence)
    confidences = [art.metadata["confidence"] for art in artifacts]
    assert all(0.9 <= conf <= 1.0 for conf in confidences), \
        f"All confidences should be >= 0.9, got {confidences}"
    
    # Assert required metadata
    for artifact in artifacts:
        assert "match_reason" in artifact.metadata
        assert "symbol_path" in artifact.metadata or artifact.metadata.get("symbol_path") is None
        assert artifact.metadata["signature_quality"] in ["strong", "medium", "weak"]
        assert artifact.metadata["framework"] == "fastapi"
        assert artifact.metadata["language"] == "python"
        assert artifact.metadata["extractor"] == "fastapi_v3"

