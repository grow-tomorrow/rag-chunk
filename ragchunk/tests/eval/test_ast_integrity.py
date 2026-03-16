"""Tests for AST integrity checks."""

import pytest

from ragchunk.core.types import Record
from ragchunk.eval.integrity import check_ast_artifact_integrity


def test_ast_artifact_integrity_valid():
    """Valid AST artifacts pass integrity checks."""
    records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            text="router.get('/api/users', handler);",
            metadata={
                "parser_kind": "tree-sitter",
                "artifact_type": "express_route",
                "start_byte": 0,
                "end_byte": 35,
            },
        ),
        Record(
            kind="chunk",
            record_id="r2",
            artifact_id="a2",
            modality="text",
            text="export function Component() {}",
            metadata={
                "parser_kind": "tree-sitter",
                "artifact_type": "component",
                "start_byte": 0,
                "end_byte": 30,
            },
        ),
    ]

    results = check_ast_artifact_integrity(records)
    assert results["valid"] == 2
    assert results["invalid"] == 0
    assert results["overlaps"] == 0


def test_ast_artifact_integrity_invalid_bounds():
    """Invalid byte bounds are detected."""
    records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            text="content",
            metadata={
                "parser_kind": "tree-sitter",
                "artifact_type": "express_route",
                "start_byte": 10,
                "end_byte": 5,  # Invalid: end < start
            },
        ),
    ]

    results = check_ast_artifact_integrity(records)
    assert results["invalid"] >= 1


def test_ast_artifact_integrity_empty_content():
    """Empty content is detected."""
    records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            text="",  # Empty
            metadata={
                "parser_kind": "tree-sitter",
                "artifact_type": "express_route",
                "start_byte": 0,
                "end_byte": 0,
            },
        ),
    ]

    results = check_ast_artifact_integrity(records)
    assert results["invalid"] >= 1


def test_ast_artifact_integrity_overlaps():
    """Overlapping spans are detected."""
    records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            text="content1",
            metadata={
                "parser_kind": "tree-sitter",
                "artifact_type": "express_route",
                "start_byte": 0,
                "end_byte": 10,
            },
        ),
        Record(
            kind="chunk",
            record_id="r2",
            artifact_id="a1",  # Same artifact
            modality="text",
            text="content2",
            metadata={
                "parser_kind": "tree-sitter",
                "artifact_type": "express_route",  # Same type
                "start_byte": 5,  # Overlaps with first
                "end_byte": 15,
            },
        ),
    ]

    results = check_ast_artifact_integrity(records)
    assert results["overlaps"] >= 1

