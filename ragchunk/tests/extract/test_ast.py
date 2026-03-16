"""Tests for AST extraction."""

import pytest
from pathlib import Path

from ragchunk.core.types import SourceRef
from ragchunk.extract.ast.extractor import ASTExtractor
from ragchunk.extract.ast.extractors.express import ExpressRouteExtractor
from ragchunk.extract.ast.extractors.react import ReactExtractor
from ragchunk.extract.ast.extractors.schema import SchemaExtractor
from ragchunk.extract.ast.registry import ast_extractor_registry
from ragchunk.core.config import ASTConfig

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "ast"


def test_express_route_extractor():
    """Test Express route extraction."""
    extractor = ExpressRouteExtractor()
    fixture_path = FIXTURES_DIR / "express_route.js"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    assert len(artifacts) >= 2  # At least 2 routes
    route_types = [a.artifact_type for a in artifacts]
    assert "express_route" in route_types

    # Check metadata
    for artifact in artifacts:
        assert "method" in artifact.metadata
        assert "path" in artifact.metadata
        assert "signature" in artifact.metadata
        assert "signature_quality" in artifact.metadata


def test_react_component_extractor():
    """Test React component extraction."""
    extractor = ReactExtractor()
    fixture_path = FIXTURES_DIR / "react_component.tsx"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    assert len(artifacts) >= 2  # At least 2 components
    component_types = [a.artifact_type for a in artifacts]
    assert "component" in component_types


def test_react_hook_extractor():
    """Test React hook extraction."""
    extractor = ReactExtractor()
    fixture_path = FIXTURES_DIR / "react_hook.ts"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    hook_artifacts = [a for a in artifacts if a.artifact_type == "hook"]
    assert len(hook_artifacts) >= 2

    for artifact in hook_artifacts:
        assert "hook_name" in artifact.metadata
        assert artifact.metadata["hook_name"].startswith("use")


def test_schema_extractor():
    """Test schema extraction."""
    extractor = SchemaExtractor()
    fixture_path = FIXTURES_DIR / "schema_zod.ts"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    assert len(artifacts) >= 2  # At least 2 schemas
    schema_types = [a.artifact_type for a in artifacts]
    assert "schema_definition" in schema_types

    for artifact in artifacts:
        assert "schema_name" in artifact.metadata
        assert "library" in artifact.metadata
        assert artifact.metadata["library"] == "zod"


def test_syntax_error_handling():
    """Test that syntax errors don't crash extraction."""
    extractor = ASTExtractor(ASTConfig(enabled=True, fallback_mode="disable"))
    fixture_path = FIXTURES_DIR / "syntax_error.js"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    # Should not raise exception
    artifacts = list(
        extractor.extract_from_file(source_ref, str(fixture_path), content)
    )

    # May return empty or fallback artifacts
    # Important: should not crash
    assert isinstance(artifacts, list)


def test_extractor_registry():
    """Test extractor registry."""
    extractors = ast_extractor_registry.list()
    assert len(extractors) > 0
    assert "express" in extractors
    assert "react" in extractors
    assert "schema" in extractors


def test_extractor_supports_file():
    """Test extractor file support detection."""
    express_extractor = ast_extractor_registry.get("express")
    react_extractor = ast_extractor_registry.get("react")

    # Express should support JS files with express
    assert express_extractor.supports_file("routes.js", "const express = require('express');")
    assert not express_extractor.supports_file("routes.js", "// no express")

    # React should support TSX files
    assert react_extractor.supports_file("component.tsx", "import React from 'react';")
    assert not react_extractor.supports_file("component.tsx", "// no react")

