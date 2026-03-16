"""Integrity evaluation checks."""

from typing import Dict, List

from ragchunk.core.types import Record
from ragchunk.extract.parsers.json import is_valid_json
from ragchunk.extract.parsers.markdown import find_code_fences


def check_markdown_fence_balance(records: List[Record]) -> Dict[str, int]:
    """
    Check markdown fence balance in records.

    Args:
        records: List of records to check

    Returns:
        Dict with counts of balanced/unbalanced chunks
    """
    balanced = 0
    unbalanced = 0

    for record in records:
        if record.kind == "chunk" and record.text and record.metadata.get("is_code_fence"):
            fences = find_code_fences(record.text)
            # Count fence markers
            fence_count = record.text.count("```")
            if fence_count % 2 == 0 and fence_count > 0:
                balanced += 1
            elif fence_count > 0:
                unbalanced += 1

    return {"balanced": balanced, "unbalanced": unbalanced}


def check_json_parseable(records: List[Record]) -> Dict[str, int]:
    """
    Check JSON parseability in records.

    Args:
        records: List of records to check

    Returns:
        Dict with counts of parseable/unparseable JSON chunks
    """
    parseable = 0
    unparseable = 0

    for record in records:
        if record.kind == "chunk" and record.text and record.metadata.get("is_json"):
            if is_valid_json(record.text):
                parseable += 1
            else:
                unparseable += 1

    return {"parseable": parseable, "unparseable": unparseable}


def check_ast_artifact_integrity(records: List[Record]) -> Dict[str, int]:
    """
    Check AST artifact integrity.

    Args:
        records: List of records to check

    Returns:
        Dict with integrity check results
    """
    valid = 0
    invalid = 0
    overlaps = 0

    # Group records by artifact_id to check for overlaps
    artifact_spans: Dict[str, List[tuple[int, int, str]]] = {}

    for record in records:
        if record.kind == "chunk" and record.metadata.get("parser_kind"):
            # This is an AST-derived chunk
            artifact_id = record.artifact_id
            start_byte = record.metadata.get("start_byte")
            end_byte = record.metadata.get("end_byte")
            artifact_type = record.metadata.get("artifact_type", "")

            if start_byte is not None and end_byte is not None:
                # Check bounds
                if start_byte < 0 or end_byte < start_byte:
                    invalid += 1
                    continue

                # Check content is non-empty
                if not record.text or len(record.text.strip()) == 0:
                    invalid += 1
                    continue

                # Track spans for overlap detection
                if artifact_id not in artifact_spans:
                    artifact_spans[artifact_id] = []
                artifact_spans[artifact_id].append((start_byte, end_byte, artifact_type))

                valid += 1
            else:
                invalid += 1

    # Check for overlaps (same artifact_type, overlapping byte ranges)
    for artifact_id, spans in artifact_spans.items():
        spans_by_type: Dict[str, List[tuple[int, int]]] = {}
        for start, end, art_type in spans:
            if art_type not in spans_by_type:
                spans_by_type[art_type] = []
            spans_by_type[art_type].append((start, end))

        # Check overlaps within each type
        for art_type, type_spans in spans_by_type.items():
            type_spans.sort()
            for i in range(len(type_spans) - 1):
                if type_spans[i][1] > type_spans[i + 1][0]:
                    overlaps += 1

    return {
        "valid": valid,
        "invalid": invalid,
        "overlaps": overlaps,
    }


def run_integrity_checks(records: List[Record]) -> Dict[str, Dict[str, int]]:
    """
    Run all integrity checks.

    Args:
        records: List of records to check

    Returns:
        Dict with check results
    """
    results = {
        "markdown_fences": check_markdown_fence_balance(records),
        "json_parseable": check_json_parseable(records),
        "ast_artifacts": check_ast_artifact_integrity(records),
    }
    return results

