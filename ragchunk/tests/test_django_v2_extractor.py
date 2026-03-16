"""Tests for Django v3 extractor.

Per plan Step 6: Golden tests for canonical Django v3 extractor.
"""

import pytest
from pathlib import Path

from ragchunk.core.types import SourceRef
from ragchunk.extractors.cst.django_v3 import DjangoV3Extractor


FIXTURES_DIR = Path(__file__).parent / "fixtures" / "django"


@pytest.fixture
def extractor():
    """Create Django v3 extractor instance."""
    return DjangoV3Extractor()


@pytest.fixture
def source_ref():
    """Create source reference."""
    return SourceRef(path="/test/repo")


@pytest.fixture
def parser_metadata():
    """Create parser metadata."""
    return {"parser_kind": "cst", "grammar_version": "1.0.0"}


class TestDjangoV3Extractor:
    """Test Django v3 extractor."""
    
    def test_supports_file_path_hint(self, extractor):
        """Test supports_file with path hint."""
        assert extractor.supports_file("models.py", "some content") is True
        assert extractor.supports_file("views.py", "some content") is True
        assert extractor.supports_file("urls.py", "some content") is True
        assert extractor.supports_file("admin.py", "some content") is True
    
    def test_supports_file_content_indicator(self, extractor):
        """Test supports_file with content indicator."""
        assert extractor.supports_file("random.py", "from django import models") is True
        assert extractor.supports_file("random.py", "import django") is True
        assert extractor.supports_file("random.py", "class X(models.Model):") is True
        assert extractor.supports_file("random.py", "urlpatterns = [") is True
    
    def test_supports_file_negative(self, extractor):
        """Test supports_file returns False for non-Django files."""
        assert extractor.supports_file("random.py", "def foo(): pass") is False
    
    def test_extract_models(self, extractor, source_ref, parser_metadata):
        """Test model extraction."""
        fixture_path = FIXTURES_DIR / "models_basic.py"
        content = fixture_path.read_text()
        
        artifacts = list(extractor.extract_from_file(
            source_ref, str(fixture_path), content, parser_metadata
        ))
        
        # Should extract User and Post models
        model_artifacts = [a for a in artifacts if a.artifact_type == "django.model"]
        assert len(model_artifacts) >= 2
        
        # Check User model
        user_artifact = next((a for a in model_artifacts if "User" in a.metadata.get("model_name", "")), None)
        assert user_artifact is not None
        assert user_artifact.artifact_type == "django.model"
        assert user_artifact.metadata["confidence"] >= 0.95
        assert user_artifact.metadata["framework"] == "django"
        assert user_artifact.metadata["language"] == "python"
        assert user_artifact.metadata["extractor"] == "django_v3"
        assert "match_reason" in user_artifact.metadata
        assert "symbol_path" in user_artifact.metadata
        assert "signature_quality" in user_artifact.metadata
    
    def test_extract_urls(self, extractor, source_ref, parser_metadata):
        """Test URL patterns extraction."""
        fixture_path = FIXTURES_DIR / "urls_basic.py"
        content = fixture_path.read_text()
        
        artifacts = list(extractor.extract_from_file(
            source_ref, str(fixture_path), content, parser_metadata
        ))
        
        # Should extract routes
        route_artifacts = [a for a in artifacts if a.artifact_type == "django.route"]
        assert len(route_artifacts) >= 4  # At least 4 routes
        
        # Check route metadata
        for route in route_artifacts:
            assert route.metadata["confidence"] >= 0.7
            assert route.metadata["framework"] == "django"
            assert "match_reason" in route.metadata
            assert "url_path" in route.metadata
    
    def test_extract_admin(self, extractor, source_ref, parser_metadata):
        """Test admin extraction."""
        fixture_path = FIXTURES_DIR / "admin_basic.py"
        content = fixture_path.read_text()
        
        artifacts = list(extractor.extract_from_file(
            source_ref, str(fixture_path), content, parser_metadata
        ))
        
        # Should extract admin registrations
        admin_artifacts = [a for a in artifacts if a.artifact_type == "django.admin"]
        assert len(admin_artifacts) >= 2  # At least 2 admin registrations
        
        # Check admin metadata
        for admin_artifact in admin_artifacts:
            assert admin_artifact.metadata["confidence"] >= 0.9
            assert admin_artifact.metadata["framework"] == "django"
            assert "match_reason" in admin_artifact.metadata
            assert "symbol_path" in admin_artifact.metadata
    
    def test_deterministic_ids(self, extractor, source_ref, parser_metadata):
        """Test deterministic artifact IDs."""
        fixture_path = FIXTURES_DIR / "models_basic.py"
        content = fixture_path.read_text()
        
        artifacts1 = list(extractor.extract_from_file(
            source_ref, str(fixture_path), content, parser_metadata
        ))
        artifacts2 = list(extractor.extract_from_file(
            source_ref, str(fixture_path), content, parser_metadata
        ))
        
        assert len(artifacts1) == len(artifacts2)
        
        # Sort by artifact_id for comparison
        artifacts1_sorted = sorted(artifacts1, key=lambda a: a.artifact_id)
        artifacts2_sorted = sorted(artifacts2, key=lambda a: a.artifact_id)
        
        for a1, a2 in zip(artifacts1_sorted, artifacts2_sorted):
            assert a1.artifact_id == a2.artifact_id
            assert a1.artifact_type == a2.artifact_type
            assert a1.content == a2.content
            assert a1.metadata == a2.metadata
    
    def test_metadata_contract(self, extractor, source_ref, parser_metadata):
        """Test that all artifacts have required metadata contract."""
        fixture_path = FIXTURES_DIR / "models_basic.py"
        content = fixture_path.read_text()
        
        artifacts = list(extractor.extract_from_file(
            source_ref, str(fixture_path), content, parser_metadata
        ))
        
        required_fields = [
            "signature",
            "signature_quality",
            "confidence",
            "framework",
            "language",
            "extractor",
            "extractor_version",
            "match_reason",
            "start_line",
            "end_line",
            "start_byte",
            "end_byte",
        ]
        
        for artifact in artifacts:
            for field in required_fields:
                assert field in artifact.metadata, f"Missing required field: {field}"
            
            # symbol_path is optional but should be present when possible
            # (not strictly required per plan, but should be there for models)
            if artifact.artifact_type == "django.model":
                assert "symbol_path" in artifact.metadata
    
    def test_confidence_thresholds(self, extractor, source_ref, parser_metadata):
        """Test confidence scoring thresholds."""
        fixture_path = FIXTURES_DIR / "models_basic.py"
        content = fixture_path.read_text()
        
        artifacts = list(extractor.extract_from_file(
            source_ref, str(fixture_path), content, parser_metadata
        ))
        
        for artifact in artifacts:
            confidence = artifact.metadata["confidence"]
            assert 0.0 <= confidence <= 1.0
            
            # Models should have high confidence
            if artifact.artifact_type == "django.model":
                assert confidence >= 0.95
            
            # Signature quality should match confidence
            signature_quality = artifact.metadata["signature_quality"]
            if confidence >= 0.95:
                assert signature_quality == "strong"
            elif confidence >= 0.8:
                assert signature_quality in ["medium", "strong"]
            else:
                assert signature_quality in ["weak", "medium"]

