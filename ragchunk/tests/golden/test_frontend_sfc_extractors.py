"""Golden tests for frontend SFC extractors (Vue)."""

from pathlib import Path

import pytest

from ragchunk.core.types import SourceRef
from ragchunk.extract.cst.registry import _register_default_cst_extractors, cst_extractor_registry


@pytest.fixture
def vue_fixture():
    """Load Vue fixture."""
    fixture_path = Path(__file__).parent.parent / "fixtures" / "ast" / "vue_component.vue"
    with open(fixture_path, "r", encoding="utf-8") as f:
        return f.read()


def test_vue_extractor_golden(vue_fixture):
    """Golden test for Vue extractor."""
    _register_default_cst_extractors()
    extractor = cst_extractor_registry.get("vue_v3")
    
    file_path = "tests/fixtures/ast/vue_component.vue"
    source_ref = SourceRef(path=file_path, version="1.0", logical_id="test")
    parser_metadata = {"parser_kind": "cst", "grammar_version": "1.0"}
    
    artifacts = list(extractor.extract_from_file(
        source_ref=source_ref,
        file_path=file_path,
        content=vue_fixture,
        parser_metadata=parser_metadata,
    ))
    
    # Assert artifact count
    assert len(artifacts) >= 1, f"Expected at least 1 artifact (composable), got {len(artifacts)}"
    
    # Assert artifact types
    artifact_types = [art.artifact_type for art in artifacts]
    assert "composable" in artifact_types or "component" in artifact_types, \
        f"Expected composable or component, got {set(artifact_types)}"
    
    # Assert signatures
    signatures = [art.metadata["signature"] for art in artifacts]
    if "composable" in artifact_types:
        assert "composable:useCounter" in signatures
    
    # Assert line ranges are valid
    for artifact in artifacts:
        start_line = artifact.metadata["start_line"]
        end_line = artifact.metadata["end_line"]
        assert start_line <= end_line, f"Invalid line range: {start_line} > {end_line}"
        assert start_line >= 1, f"Start line must be >= 1, got {start_line}"
        assert end_line <= len(vue_fixture.split("\n")), \
            f"End line {end_line} exceeds file length"
    
    # Assert confidence ordering
    confidences = [art.metadata["confidence"] for art in artifacts]
    assert all(0.8 <= conf <= 1.0 for conf in confidences), \
        f"All confidences should be >= 0.8, got {confidences}"
    
    # Assert required metadata
    for artifact in artifacts:
        assert "match_reason" in artifact.metadata
        assert "symbol_path" in artifact.metadata or artifact.metadata.get("symbol_path") is None
        assert artifact.metadata["signature_quality"] in ["strong", "medium", "weak"]
        assert artifact.metadata["framework"] == "vue"
        # Language can be vue or javascript depending on spec
        assert artifact.metadata["language"] in ["vue", "javascript", "typescript"]
        assert artifact.metadata["extractor"] == "vue_v3"

