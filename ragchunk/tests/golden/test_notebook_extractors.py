"""Golden tests for Jupyter notebook extractors."""

import json
from pathlib import Path

import pytest

from ragchunk.core.types import SourceRef
from ragchunk.extract.cst.registry import _register_default_cst_extractors, cst_extractor_registry


@pytest.fixture
def jupyter_fixture():
    """Load Jupyter notebook fixture."""
    fixture_path = Path(__file__).parent.parent.parent / "fixtures" / "ast" / "sample_notebook.ipynb"
    with open(fixture_path, "r", encoding="utf-8") as f:
        return f.read()


def test_jupyter_extractor_golden(jupyter_fixture):
    """Golden test for Jupyter extractor."""
    _register_default_cst_extractors()
    extractor = cst_extractor_registry.get("jupyter_v2")
    
    file_path = "tests/fixtures/ast/sample_notebook.ipynb"
    source_ref = SourceRef(path=file_path, version="1.0", logical_id="test")
    parser_metadata = {"parser_kind": "cst", "grammar_version": "1.0"}
    
    artifacts = list(extractor.extract_from_file(
        source_ref=source_ref,
        file_path=file_path,
        content=jupyter_fixture,
        parser_metadata=parser_metadata,
    ))
    
    # Parse notebook to count cells
    notebook = json.loads(jupyter_fixture)
    cells = notebook.get("cells", [])
    
    # Assert artifact count (at least code cells)
    code_cells = [c for c in cells if c.get("cell_type") == "code"]
    assert len(artifacts) >= len(code_cells), \
        f"Expected at least {len(code_cells)} code cell artifacts, got {len(artifacts)}"
    
    # Assert artifact types
    artifact_types = [art.artifact_type for art in artifacts]
    assert "notebook_code_cell" in artifact_types or "notebook_function" in artifact_types, \
        f"Expected notebook_code_cell or notebook_function, got {set(artifact_types)}"
    
    # Assert signatures
    signatures = [art.metadata["signature"] for art in artifacts]
    if "notebook_function" in artifact_types:
        assert any("function:process_data" in sig for sig in signatures)
    
    # Assert line ranges are valid
    for artifact in artifacts:
        start_line = artifact.metadata["start_line"]
        end_line = artifact.metadata["end_line"]
        assert start_line <= end_line, f"Invalid line range: {start_line} > {end_line}"
        assert start_line >= 1, f"Start line must be >= 1, got {start_line}"
    
    # Assert confidence ordering
    confidences = [art.metadata["confidence"] for art in artifacts]
    assert all(0.8 <= conf <= 1.0 for conf in confidences), \
        f"All confidences should be >= 0.8, got {confidences}"
    
    # Assert required metadata
    for artifact in artifacts:
        assert "match_reason" in artifact.metadata
        assert "symbol_path" in artifact.metadata or artifact.metadata.get("symbol_path") is None
        assert artifact.metadata["signature_quality"] in ["strong", "medium", "weak"]
        assert artifact.metadata["framework"] == "jupyter"
        assert artifact.metadata["extractor"] == "jupyter_v2"

