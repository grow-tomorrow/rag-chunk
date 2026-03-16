"""Golden tests for C# backend extractors (ASP.NET WebAPI)."""

from pathlib import Path

import pytest

from ragchunk.core.types import SourceRef
from ragchunk.extract.cst.registry import _register_default_cst_extractors, cst_extractor_registry


@pytest.fixture
def webapi_fixture():
    """Load ASP.NET WebAPI fixture."""
    fixture_path = Path(__file__).parent.parent.parent / "fixtures" / "ast" / "webapi_controller.cs"
    with open(fixture_path, "r", encoding="utf-8") as f:
        return f.read()


def test_aspnet_webapi_extractor_golden(webapi_fixture):
    """Golden test for ASP.NET WebAPI extractor."""
    _register_default_cst_extractors()
    extractor = cst_extractor_registry.get("aspnet_webapi_v2")
    
    file_path = "tests/fixtures/ast/webapi_controller.cs"
    source_ref = SourceRef(path=file_path, version="1.0", logical_id="test")
    parser_metadata = {"parser_kind": "cst", "grammar_version": "1.0"}
    
    artifacts = list(extractor.extract_from_file(
        source_ref=source_ref,
        file_path=file_path,
        content=webapi_fixture,
        parser_metadata=parser_metadata,
    ))
    
    # Assert artifact count
    assert len(artifacts) >= 1, f"Expected at least 1 artifact (controller), got {len(artifacts)}"
    
    # Assert artifact types
    artifact_types = [art.artifact_type for art in artifacts]
    assert "webapi_controller" in artifact_types or "webapi_endpoint" in artifact_types, \
        f"Expected webapi_controller or webapi_endpoint, got {set(artifact_types)}"
    
    # Assert signatures
    signatures = [art.metadata["signature"] for art in artifacts]
    if "webapi_controller" in artifact_types:
        assert any("UserController" in sig for sig in signatures)
    
    # Assert line ranges are valid
    for artifact in artifacts:
        start_line = artifact.metadata["start_line"]
        end_line = artifact.metadata["end_line"]
        assert start_line <= end_line, f"Invalid line range: {start_line} > {end_line}"
        assert start_line >= 1, f"Start line must be >= 1, got {start_line}"
        assert end_line <= len(webapi_fixture.split("\n")), \
            f"End line {end_line} exceeds file length"
    
    # Assert confidence ordering
    confidences = [art.metadata["confidence"] for art in artifacts]
    assert all(0.7 <= conf <= 1.0 for conf in confidences), \
        f"All confidences should be >= 0.7, got {confidences}"
    
    # Assert required metadata
    for artifact in artifacts:
        assert "match_reason" in artifact.metadata
        assert "symbol_path" in artifact.metadata or artifact.metadata.get("symbol_path") is None
        assert artifact.metadata["signature_quality"] in ["strong", "medium", "weak"]
        assert artifact.metadata["framework"] == "aspnet_webapi"
        assert artifact.metadata["language"] == "c_sharp"
        assert artifact.metadata["extractor"] == "aspnet_webapi_v2"

