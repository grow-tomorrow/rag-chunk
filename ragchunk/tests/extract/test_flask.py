"""Tests for Flask extractor."""

import pytest
from pathlib import Path

from ragchunk.core.types import SourceRef
from ragchunk.extract.ast.extractors.flask import FlaskExtractor
from ragchunk.tests.extract.conftest import FIXTURES_DIR, assert_deterministic, assert_metadata_complete


def test_flask_route_extraction():
    """Test Flask route extraction."""
    extractor = FlaskExtractor()
    fixture_path = FIXTURES_DIR / "flask_app.py"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    assert len(artifacts) >= 4  # At least 4 routes
    route_types = [a.artifact_type for a in artifacts]
    assert "flask_route" in route_types

    # Check metadata
    for artifact in artifacts:
        assert_metadata_complete(artifact)
        assert "method" in artifact.metadata or "methods" in artifact.metadata
        assert "path" in artifact.metadata or "route" in artifact.metadata


def test_flask_blueprint_extraction():
    """Test Flask blueprint extraction."""
    extractor = FlaskExtractor()
    fixture_path = FIXTURES_DIR / "flask_app.py"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    blueprint_artifacts = [a for a in artifacts if a.artifact_type == "flask_blueprint"]
    assert len(blueprint_artifacts) >= 1


def test_flask_deterministic():
    """Test Flask extraction is deterministic."""
    extractor = FlaskExtractor()
    fixture_path = FIXTURES_DIR / "flask_app.py"
    assert_deterministic(extractor, fixture_path)


def test_flask_supports_file():
    """Test Flask file support detection."""
    extractor = FlaskExtractor()

    # Should support Python files with Flask
    assert extractor.supports_file("routes.py", "from flask import Flask\n@app.route('/')")
    assert extractor.supports_file("app.py", "from flask import Blueprint")
    assert not extractor.supports_file("routes.py", "# no flask here")
    assert not extractor.supports_file("routes.js", "from flask import Flask")


def test_flask_error_handling():
    """Test Flask extractor handles errors gracefully."""
    extractor = FlaskExtractor()
    source_ref = SourceRef(path="/test")

    # Malformed code should not crash
    artifacts = list(
        extractor.extract_from_file(
            source_ref, "test.py", "invalid python code @@@", {"parser_kind": "test"}
        )
    )
    # Should return empty list or partial results, not crash
    assert isinstance(artifacts, list)

