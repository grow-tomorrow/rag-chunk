"""Tests for Django v3 CST extractor (canonical example)."""

import pytest
from pathlib import Path

from ragchunk.core.types import SourceRef
from ragchunk.extractors.cst.django_v3 import DjangoV3Extractor
from ragchunk.tests.extract.conftest import FIXTURES_DIR, assert_deterministic, assert_metadata_complete


def test_django_v3_model_extraction():
    """Test Django model extraction."""
    extractor = DjangoV3Extractor()
    fixture_path = FIXTURES_DIR / "django_views.py"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    model_artifacts = [a for a in artifacts if a.artifact_type == "django.model"]
    assert len(model_artifacts) >= 1

    for artifact in model_artifacts:
        assert_metadata_complete(artifact)
        assert artifact.metadata.get("confidence", 0) >= 0.95
        assert artifact.metadata.get("framework") == "django"
        assert artifact.metadata.get("extractor") == "django_v3"


def test_django_v3_view_extraction():
    """Test Django view extraction."""
    extractor = DjangoV3Extractor()
    fixture_path = FIXTURES_DIR / "django_views.py"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    view_artifacts = [a for a in artifacts if a.artifact_type in ("django.view_function", "django.view_class")]
    assert len(view_artifacts) >= 1


def test_django_v3_deterministic():
    """Test Django v3 extraction is deterministic."""
    extractor = DjangoV3Extractor()
    fixture_path = FIXTURES_DIR / "django_views.py"
    assert_deterministic(extractor, fixture_path)


def test_django_v3_supports_file():
    """Test Django v3 file support detection."""
    extractor = DjangoV3Extractor()

    # Path hints
    assert extractor.supports_file("models.py", "class User(models.Model):")
    assert extractor.supports_file("views.py", "def my_view(request):")
    assert extractor.supports_file("urls.py", "urlpatterns = [")
    
    # Content indicators
    assert extractor.supports_file("any.py", "from django import models")
    assert extractor.supports_file("any.py", "models.Model")
    
    # Should not support non-Django files
    assert not extractor.supports_file("other.py", "# no django here")


def test_django_v3_confidence_scoring():
    """Test that Django v3 provides confidence scores."""
    extractor = DjangoV3Extractor()
    fixture_path = FIXTURES_DIR / "django_views.py"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    for artifact in artifacts:
        assert "confidence" in artifact.metadata
        confidence = artifact.metadata["confidence"]
        assert 0.0 <= confidence <= 1.0


def test_django_v3_signature_quality():
    """Test signature quality assignment."""
    extractor = DjangoV3Extractor()
    fixture_path = FIXTURES_DIR / "django_views.py"
    content = fixture_path.read_text()

    source_ref = SourceRef(path=str(fixture_path))
    artifacts = list(
        extractor.extract_from_file(
            source_ref, str(fixture_path), content, {"parser_kind": "test"}
        )
    )

    for artifact in artifacts:
        assert "signature_quality" in artifact.metadata
        quality = artifact.metadata["signature_quality"]
        assert quality in ("strong", "medium", "weak")

