"""Tests for integrity checks."""

import pytest

from ragchunk.core.types import Record
from ragchunk.eval.integrity import check_json_parseable, check_markdown_fence_balance, run_integrity_checks


def test_markdown_fence_balance():
    """Fence balance check works."""
    records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            text="```python\ncode\n```",
            metadata={"is_code_fence": True},
        ),
        Record(
            kind="chunk",
            record_id="r2",
            artifact_id="a2",
            modality="text",
            text="```python\ncode",
            metadata={"is_code_fence": True},
        ),
    ]

    results = check_markdown_fence_balance(records)
    assert results["balanced"] == 1
    assert results["unbalanced"] == 1


def test_json_parseable():
    """JSON parseability check works."""
    records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            text='{"key": "value"}',
            metadata={"is_json": True},
        ),
        Record(
            kind="chunk",
            record_id="r2",
            artifact_id="a2",
            modality="text",
            text="{invalid}",
            metadata={"is_json": True},
        ),
    ]

    results = check_json_parseable(records)
    assert results["parseable"] == 1
    assert results["unparseable"] == 1


def test_run_integrity_checks():
    """Integrity check runner works."""
    records = [
        Record(
            kind="chunk",
            record_id="r1",
            artifact_id="a1",
            modality="text",
            text="```python\ncode\n```",
            metadata={"is_code_fence": True},
        ),
    ]

    results = run_integrity_checks(records)
    assert "markdown_fences" in results
    assert "json_parseable" in results

