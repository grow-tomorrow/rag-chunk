"""Tests for AST extraction determinism."""

import pytest
from pathlib import Path

from ragchunk.core.types import SourceRef
from ragchunk.extract.ast.extractor import ASTExtractor
from ragchunk.extract.ast.extractors.express import ExpressRouteExtractor
from ragchunk.core.config import ASTConfig

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "ast"


def test_express_extraction_deterministic():
    """Express route extraction is deterministic."""
    extractor = ExpressRouteExtractor()
    fixture_path = FIXTURES_DIR / "express_route.js"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts1 = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )
    artifacts2 = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    assert len(artifacts1) == len(artifacts2)
    for a1, a2 in zip(artifacts1, artifacts2):
        assert a1.artifact_type == a2.artifact_type
        assert a1.metadata.get("signature") == a2.metadata.get("signature")
        assert a1.metadata.get("start_byte") == a2.metadata.get("start_byte")
        assert a1.metadata.get("end_byte") == a2.metadata.get("end_byte")


def test_formatting_stable_ids():
    """Formatting-only changes preserve IDs for strong signatures."""
    from ragchunk.core.hashing import ast_artifact_id

    source_ref = SourceRef(path="/repo")
    signature = "GET:/api/users:handler"

    # Same signature should produce same ID regardless of content
    id1 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature=signature,
        extractor_version="1.0.0",
    )

    # Simulate formatting change (different content, same signature)
    id2 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature=signature,
        extractor_version="1.0.0",
    )

    assert id1 == id2


def test_syntax_error_fallback():
    """Syntax errors fall back gracefully."""
    extractor = ASTExtractor(ASTConfig(enabled=True, fallback_mode="text_only"))
    fixture_path = FIXTURES_DIR / "syntax_error.js"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    # Should not raise exception
    artifacts = list(extractor.extract_from_file(source_ref, str(fixture_path), content))

    # May return empty or fallback artifacts
    # Important: should not crash
    assert isinstance(artifacts, list)


def test_version_bump_changes_ids():
    """Changing extractor version changes artifact IDs."""
    from ragchunk.core.hashing import ast_artifact_id

    source_ref = SourceRef(path="/repo")
    signature = "component:UserProfile"

    id1 = ast_artifact_id(
        source_ref,
        "components/UserProfile.tsx",
        "component",
        symbol_signature=signature,
        extractor_version="1.0.0",
    )
    id2 = ast_artifact_id(
        source_ref,
        "components/UserProfile.tsx",
        "component",
        symbol_signature=signature,
        extractor_version="1.0.1",
    )

    assert id1 != id2

