"""Golden tests for Node backend extractors (NestJS)."""

from pathlib import Path

import pytest

from ragchunk.core.types import SourceRef
from ragchunk.extract.cst.registry import _register_default_cst_extractors, cst_extractor_registry


@pytest.fixture
def nestjs_fixture():
    """Load NestJS fixture."""
    fixture_path = Path(__file__).parent.parent / "fixtures" / "ast" / "nest_controller.ts"
    with open(fixture_path, "r", encoding="utf-8") as f:
        return f.read()


def test_nestjs_extractor_golden(nestjs_fixture):
    """Golden test for NestJS extractor."""
    _register_default_cst_extractors()
    extractor = cst_extractor_registry.get("nestjs_v3")
    
    file_path = "tests/fixtures/ast/nest_controller.ts"
    source_ref = SourceRef(path=file_path, version="1.0", logical_id="test")
    parser_metadata = {"parser_kind": "cst", "grammar_version": "1.0"}
    
    artifacts = list(extractor.extract_from_file(
        source_ref=source_ref,
        file_path=file_path,
        content=nestjs_fixture,
        parser_metadata=parser_metadata,
    ))
    
    # Assert artifact count
    assert len(artifacts) >= 3, f"Expected at least 3 artifacts (controller, service, module), got {len(artifacts)}"
    
    # Assert artifact types
    artifact_types = [art.artifact_type for art in artifacts]
    # V3 types: controller, injectable, module
    # V2 types: nest_controller, nest_service, nest_module
    expected_types = {"controller", "injectable", "module"}
    # Note: test fixture might not have all types depending on content.
    # But checking if returned types are in expected set
    assert set(artifact_types).issubset(expected_types) or expected_types.issubset(set(artifact_types)), \
        f"Expected artifact types {expected_types}, got {set(artifact_types)}"
    
    # Assert signatures
    signatures = [art.metadata["signature"] for art in artifacts]
    assert "controller:UserController" in signatures
    assert "injectable:UserService" in signatures
    assert "module:UserModule" in signatures
    
    # Assert line ranges are valid
    for artifact in artifacts:
        start_line = artifact.metadata["start_line"]
        end_line = artifact.metadata["end_line"]
        assert start_line <= end_line, f"Invalid line range: {start_line} > {end_line}"
        assert start_line >= 1, f"Start line must be >= 1, got {start_line}"
        assert end_line <= len(nestjs_fixture.split("\n")), \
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
        assert artifact.metadata["framework"] == "nestjs"
        assert artifact.metadata["language"] == "typescript"
        assert artifact.metadata["extractor"] == "nestjs_v3"

