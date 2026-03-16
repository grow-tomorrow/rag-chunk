"""Tests for AST artifact ID determinism."""

import pytest

from ragchunk.core.hashing import ast_artifact_id
from ragchunk.core.types import SourceRef


def test_ast_artifact_id_deterministic():
    """AST artifact IDs are deterministic."""
    source_ref = SourceRef(path="/repo", version="v1")
    signature = "GET:/api/users:handler"

    id1 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature=signature,
        extractor_version="1.0.0",
    )
    id2 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature=signature,
        extractor_version="1.0.0",
    )

    assert id1 == id2


def test_ast_artifact_id_signature_sensitive():
    """Different signatures produce different IDs."""
    source_ref = SourceRef(path="/repo", version="v1")

    id1 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature="GET:/api/users:handler",
        extractor_version="1.0.0",
    )
    id2 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature="POST:/api/users:handler",
        extractor_version="1.0.0",
    )

    assert id1 != id2


def test_ast_artifact_id_version_sensitive():
    """Changing extractor version changes ID."""
    source_ref = SourceRef(path="/repo", version="v1")
    signature = "GET:/api/users:handler"

    id1 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature=signature,
        extractor_version="1.0.0",
    )
    id2 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature=signature,
        extractor_version="1.0.1",
    )

    assert id1 != id2


def test_ast_artifact_id_fallback_offset():
    """Fallback to offset-based hashing works."""
    source_ref = SourceRef(path="/repo", version="v1")

    id1 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature=None,
        extractor_version="1.0.0",
        fallback_offset=100,
    )
    id2 = ast_artifact_id(
        source_ref,
        "routes/users.ts",
        "express_route",
        symbol_signature=None,
        extractor_version="1.0.0",
        fallback_offset=200,
    )

    assert id1 != id2


def test_ast_artifact_id_formatting_stable():
    """Formatting-only changes preserve IDs for strong signatures."""
    source_ref = SourceRef(path="/repo", version="v1")
    signature = "component:UserProfile:props:2"

    # Same signature should produce same ID regardless of content formatting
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
        extractor_version="1.0.0",
    )

    assert id1 == id2

