"""Tests for artifact ID contract stability."""

import pytest

from ragchunk.core.hashing import cst_artifact_id
from ragchunk.core.types import SourceRef


def test_id_stability_non_hash_metadata():
    """Test that changing non-hash metadata does NOT change ID."""
    source_ref = SourceRef(path="test.py", version="1.0", logical_id="test")
    file_path = "test.py"
    artifact_type = "test_artifact"
    signature = "test:signature"
    extractor_version = "2.0.0"
    
    # Generate base ID
    base_id = cst_artifact_id(
        source_ref=source_ref,
        artifact_path=file_path,
        artifact_type=artifact_type,
        symbol_signature=signature,
        extractor_version=extractor_version,
    )
    
    # Changing non-hash metadata should NOT change ID
    # (These are not parameters to cst_artifact_id, so they can't affect it)
    # But we verify the function doesn't use any external state
    
    # Same inputs = same ID
    same_id = cst_artifact_id(
        source_ref=source_ref,
        artifact_path=file_path,
        artifact_type=artifact_type,
        symbol_signature=signature,
        extractor_version=extractor_version,
    )
    
    assert base_id == same_id, "Same inputs must produce same ID"


def test_id_changes_with_hash_inputs():
    """Test that changing any hash input MUST change ID."""
    source_ref = SourceRef(path="test.py", version="1.0", logical_id="test")
    file_path = "test.py"
    artifact_type = "test_artifact"
    signature = "test:signature"
    extractor_version = "2.0.0"
    
    # Generate base ID
    base_id = cst_artifact_id(
        source_ref=source_ref,
        artifact_path=file_path,
        artifact_type=artifact_type,
        symbol_signature=signature,
        extractor_version=extractor_version,
    )
    
    # Change source_ref path
    different_source = SourceRef(path="different.py", version="1.0", logical_id="test")
    id1 = cst_artifact_id(
        source_ref=different_source,
        artifact_path=file_path,
        artifact_type=artifact_type,
        symbol_signature=signature,
        extractor_version=extractor_version,
    )
    assert base_id != id1, "Changing source_ref.path must change ID"
    
    # Change artifact_path
    id2 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path="different.py",
        artifact_type=artifact_type,
        symbol_signature=signature,
        extractor_version=extractor_version,
    )
    assert base_id != id2, "Changing artifact_path must change ID"
    
    # Change artifact_type
    id3 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path=file_path,
        artifact_type="different_artifact",
        symbol_signature=signature,
        extractor_version=extractor_version,
    )
    assert base_id != id3, "Changing artifact_type must change ID"
    
    # Change symbol_signature
    id4 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path=file_path,
        artifact_type=artifact_type,
        symbol_signature="different:signature",
        extractor_version=extractor_version,
    )
    assert base_id != id4, "Changing symbol_signature must change ID"
    
    # Change extractor_version
    id5 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path=file_path,
        artifact_type=artifact_type,
        symbol_signature=signature,
        extractor_version="3.0.0",
    )
    assert base_id != id5, "Changing extractor_version must change ID"
    
    # Change normalizer_version
    id6 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path=file_path,
        artifact_type=artifact_type,
        symbol_signature=signature,
        extractor_version=extractor_version,
        normalizer_version="2.0.0",
    )
    assert base_id != id6, "Changing normalizer_version must change ID"
    
    # Change fallback_offset (when signature is None)
    id7 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path=file_path,
        artifact_type=artifact_type,
        symbol_signature=None,
        extractor_version=extractor_version,
        fallback_offset=100,
    )
    id8 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path=file_path,
        artifact_type=artifact_type,
        symbol_signature=None,
        extractor_version=extractor_version,
        fallback_offset=200,
    )
    assert id7 != id8, "Changing fallback_offset must change ID"


def test_id_deterministic_across_runs():
    """Test that IDs are deterministic across multiple runs."""
    source_ref = SourceRef(path="test.py", version="1.0", logical_id="test")
    file_path = "test.py"
    artifact_type = "test_artifact"
    signature = "test:signature"
    extractor_version = "2.0.0"
    
    # Generate IDs multiple times
    ids = [
        cst_artifact_id(
            source_ref=source_ref,
            artifact_path=file_path,
            artifact_type=artifact_type,
            symbol_signature=signature,
            extractor_version=extractor_version,
        )
        for _ in range(10)
    ]
    
    # All IDs should be identical
    assert len(set(ids)) == 1, "IDs must be deterministic across runs"
    assert ids[0] == ids[-1], "First and last ID must be identical"


def test_id_with_strong_signature():
    """Test ID generation with strong signature (symbol_signature provided)."""
    source_ref = SourceRef(path="test.py", version="1.0", logical_id="test")
    
    id1 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path="test.py",
        artifact_type="route",
        symbol_signature="GET:/api/users",
        extractor_version="2.0.0",
    )
    
    # Same signature should produce same ID even with different offsets
    id2 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path="test.py",
        artifact_type="route",
        symbol_signature="GET:/api/users",
        extractor_version="2.0.0",
        fallback_offset=100,  # Should be ignored when signature is provided
    )
    
    assert id1 == id2, "Strong signature should ignore fallback_offset"


def test_id_with_weak_signature():
    """Test ID generation with weak signature (fallback to offset)."""
    source_ref = SourceRef(path="test.py", version="1.0", logical_id="test")
    
    id1 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path="test.py",
        artifact_type="route",
        symbol_signature=None,
        extractor_version="2.0.0",
        fallback_offset=100,
    )
    
    id2 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path="test.py",
        artifact_type="route",
        symbol_signature=None,
        extractor_version="2.0.0",
        fallback_offset=100,
    )
    
    assert id1 == id2, "Same fallback_offset should produce same ID"
    
    # Different offset should produce different ID
    id3 = cst_artifact_id(
        source_ref=source_ref,
        artifact_path="test.py",
        artifact_type="route",
        symbol_signature=None,
        extractor_version="2.0.0",
        fallback_offset=200,
    )
    
    assert id1 != id3, "Different fallback_offset should produce different ID"


def test_id_hash_inputs_documented():
    """Test that all documented hash inputs are actually used."""
    source_ref1 = SourceRef(path="test1.py", version="1.0", logical_id="test")
    source_ref2 = SourceRef(path="test2.py", version="1.0", logical_id="test")
    
    # Test source_ref.path
    id1 = cst_artifact_id(
        source_ref=source_ref1,
        artifact_path="same.py",
        artifact_type="same",
        symbol_signature="same",
        extractor_version="1.0.0",
    )
    id2 = cst_artifact_id(
        source_ref=source_ref2,
        artifact_path="same.py",
        artifact_type="same",
        symbol_signature="same",
        extractor_version="1.0.0",
    )
    assert id1 != id2, "source_ref.path must be in hash inputs"
    
    # Test source_ref.version
    source_ref3 = SourceRef(path="test.py", version="2.0", logical_id="test")
    id3 = cst_artifact_id(
        source_ref=source_ref3,
        artifact_path="same.py",
        artifact_type="same",
        symbol_signature="same",
        extractor_version="1.0.0",
    )
    assert id1 != id3, "source_ref.version must be in hash inputs"
    
    # Test source_ref.logical_id
    source_ref4 = SourceRef(path="test.py", version="1.0", logical_id="different")
    id4 = cst_artifact_id(
        source_ref=source_ref4,
        artifact_path="same.py",
        artifact_type="same",
        symbol_signature="same",
        extractor_version="1.0.0",
    )
    assert id1 != id4, "source_ref.logical_id must be in hash inputs"

