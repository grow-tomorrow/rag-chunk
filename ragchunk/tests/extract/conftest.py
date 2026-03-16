"""Shared test utilities for extractor tests."""

import pytest
from pathlib import Path
from typing import List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "ast"


def assert_metadata_complete(artifact: Artifact, required_fields: List[str] = None):
    """
    Validate that artifact has required metadata fields.

    Args:
        artifact: Artifact to validate
        required_fields: List of required metadata keys (defaults to standard set)
    """
    if required_fields is None:
        required_fields = [
            "signature",
            "signature_quality",
            "start_line",
            "end_line",
            "start_byte",
            "end_byte",
            "extractor_version",
        ]

    for field in required_fields:
        assert field in artifact.metadata, f"Missing required metadata field: {field}"


def assert_deterministic(extractor: ASTArtifactExtractor, fixture_path: Path):
    """
    Verify that extractor produces deterministic output.

    Args:
        extractor: Extractor instance
        fixture_path: Path to fixture file
    """
    content = fixture_path.read_text()
    source_ref = SourceRef(path=str(fixture_path))

    # Run extraction twice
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

    # Should produce same number of artifacts
    assert len(artifacts1) == len(artifacts2), "Extraction not deterministic - different artifact counts"

    # Each artifact should match
    for a1, a2 in zip(artifacts1, artifacts2):
        assert a1.artifact_type == a2.artifact_type, "Artifact types differ"
        assert a1.metadata.get("signature") == a2.metadata.get("signature"), "Signatures differ"
        assert a1.metadata.get("start_byte") == a2.metadata.get("start_byte"), "Start positions differ"
        assert a2.metadata.get("end_byte") == a2.metadata.get("end_byte"), "End positions differ"


@pytest.fixture
def extractor_test_helper():
    """
    Helper fixture for running standard extractor tests.

    Returns a function that:
    1. Loads fixture
    2. Runs extractor
    3. Validates basic assertions
    """

    def _helper(extractor: ASTArtifactExtractor, fixture_name: str, min_artifacts: int = 1):
        """
        Run standard extractor test.

        Args:
            extractor: Extractor instance
            fixture_name: Name of fixture file (relative to fixtures/ast/)
            min_artifacts: Minimum number of artifacts expected

        Returns:
            List of extracted artifacts
        """
        fixture_path = FIXTURES_DIR / fixture_name
        if not fixture_path.exists():
            pytest.skip(f"Fixture {fixture_name} not found")

        content = fixture_path.read_text()
        source_ref = SourceRef(path=str(fixture_path))

        artifacts = list(
            extractor.extract_from_file(
                source_ref, str(fixture_path), content, {"parser_kind": "test"}
            )
        )

        assert len(artifacts) >= min_artifacts, f"Expected at least {min_artifacts} artifacts, got {len(artifacts)}"

        # Validate each artifact
        for artifact in artifacts:
            assert artifact.artifact_id, "Artifact ID missing"
            assert artifact.artifact_type, "Artifact type missing"
            assert artifact.content, "Artifact content missing"
            assert_metadata_complete(artifact)

        return artifacts

    return _helper

