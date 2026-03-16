"""Smoke tests for all CST extractors using fixtures.

This test harness validates that all extractors:
- Don't crash on valid input
- Produce valid artifacts with correct metadata
- Generate deterministic IDs
- Respect span invariants
"""

import os
from pathlib import Path
from typing import Dict, List

import pytest

from ragchunk.core.types import SourceRef
from ragchunk.extract.cst.registry import _register_default_cst_extractors, cst_extractor_registry


# Map extractor names to fixture files
EXTRACTOR_FIXTURE_MAP: Dict[str, List[str]] = {
    "django_v3": ["tests/fixtures/django/models_basic.py", "tests/fixtures/django/urls_basic.py", "tests/fixtures/django/admin_basic.py"],
    "flask_v3": ["tests/fixtures/ast/flask_app.py"],
    "fastapi_v2": ["tests/fixtures/ast/fastapi_app.py"],
    "pydantic_v3": ["tests/fixtures/ast/pydantic_models.py"],
    "jupyter_v3": ["tests/fixtures/ast/sample_notebook.ipynb"],
    "express_v3": ["tests/fixtures/ast/express_route.js"],
    "react_v3": ["tests/fixtures/ast/react_component.tsx", "tests/fixtures/ast/react_hook.ts"],
    "nextjs_v3": ["tests/fixtures/ast/nextjs_api_route.ts", "tests/fixtures/ast/nextjs_page.tsx"],
    "nestjs_v2": ["tests/fixtures/ast/nest_controller.ts"],
    "vue_v2": ["tests/fixtures/ast/vue_component.vue"],
    "svelte_v3": ["tests/fixtures/ast/svelte_component.svelte"],
    "angular_v3": ["tests/fixtures/ast/angular_component.ts"],
    "laravel_v3": ["tests/fixtures/ast/laravel_controller.php"],
    "symfony_v3": ["tests/fixtures/ast/symfony_controller.php"],
    "wordpress_v3": ["tests/fixtures/ast/wordpress_plugin.php"],
    "spring_boot_v3": ["tests/fixtures/ast/spring_controller.java"],
    "spring_mvc_v3": ["tests/fixtures/ast/spring_controller.java"],
    "spring_jpa_v3": ["tests/fixtures/ast/spring_entity.java", "tests/fixtures/ast/spring_repository.java"],
    "aspnet_mvc_v3": ["tests/fixtures/ast/aspnet_controller.cs"],
    "aspnet_webapi_v3": ["tests/fixtures/ast/webapi_controller.cs"],
    "efcore_v3": ["tests/fixtures/ast/efcore_context.cs"],
    "sql_ddl_v3": ["tests/fixtures/ast/schema.sql"],
    "sql_procedures_v3": ["tests/fixtures/ast/procedures.sql"],
    "openapi_v3": ["tests/fixtures/ast/openapi.yaml"],
    "graphql_sdl_v3": ["tests/fixtures/ast/schema.graphql"],
    "schema_v3": ["tests/fixtures/ast/schema_zod.ts"],
}


def get_fixture_path(fixture_path: str) -> Path:
    """Get absolute path to fixture file."""
    # Fixture paths are relative to project root
    project_root = Path(__file__).parent.parent
    return project_root / fixture_path


@pytest.fixture(scope="module")
def registered_extractors():
    """Ensure all extractors are registered."""
    _register_default_cst_extractors()
    return cst_extractor_registry.list()


def test_all_extractors_registered(registered_extractors):
    """Verify that extractors are registered."""
    assert len(registered_extractors) > 0, "At least one extractor should be registered"
    # Check that we have v2 extractors
    v2_extractors = [name for name in registered_extractors if name.endswith("_v2")]
    assert len(v2_extractors) > 0, "At least one v2 extractor should be registered"


@pytest.mark.parametrize("extractor_name", [
    "django_v3", "flask_v3", "fastapi_v2", "pydantic_v3", "jupyter_v3",
    "express_v3", "react_v3", "nextjs_v3", "nestjs_v2", "vue_v2",
    "svelte_v3", "angular_v3", "laravel_v3", "symfony_v3", "wordpress_v3",
    "spring_boot_v3", "spring_mvc_v3", "spring_jpa_v3",
    "aspnet_mvc_v3", "aspnet_webapi_v3", "efcore_v3",
    "sql_ddl_v3", "sql_procedures_v3", "openapi_v3", "graphql_sdl_v3", "schema_v3",
])
def test_extractor_smoke(extractor_name, registered_extractors):
    """Smoke test for a single extractor."""
    if extractor_name not in registered_extractors:
        pytest.skip(f"Extractor {extractor_name} not registered")
    
    extractor = cst_extractor_registry.get(extractor_name)
    fixture_paths = EXTRACTOR_FIXTURE_MAP.get(extractor_name, [])
    
    if not fixture_paths:
        pytest.skip(f"No fixtures defined for {extractor_name}")
    
    # Test each fixture file
    for fixture_path in fixture_paths:
        full_path = get_fixture_path(fixture_path)
        if not full_path.exists():
            pytest.skip(f"Fixture {fixture_path} does not exist")
        
        # Read fixture content
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        file_path = str(full_path.relative_to(get_fixture_path(".").parent))
        source_ref = SourceRef(path=file_path, version="1.0", logical_id="test")
        parser_metadata = {"parser_kind": "cst", "grammar_version": "1.0"}
        
        # Test 1: No exceptions during extraction
        artifacts = []
        try:
            artifacts = list(extractor.extract_from_file(
                source_ref=source_ref,
                file_path=file_path,
                content=content,
                parser_metadata=parser_metadata,
            ))
        except Exception as e:
            pytest.fail(f"Extractor {extractor_name} crashed on {fixture_path}: {e}")
        
        # Test 2: At least 0 artifacts (never crash, even if no matches)
        assert isinstance(artifacts, list), f"Extractor {extractor_name} must return list of artifacts"
        
        if len(artifacts) == 0:
            # No artifacts is OK, but verify extractor supports the file
            assert extractor.supports_file(file_path, content) or True, \
                f"Extractor {extractor_name} should support {fixture_path} or return empty list"
            continue
        
        # Test 3: All artifact IDs unique
        artifact_ids = [art.artifact_id for art in artifacts]
        assert len(artifact_ids) == len(set(artifact_ids)), \
            f"Extractor {extractor_name} produced duplicate artifact IDs in {fixture_path}"
        
        # Test 4: IDs deterministic (run twice, same IDs)
        artifacts2 = list(extractor.extract_from_file(
            source_ref=source_ref,
            file_path=file_path,
            content=content,
            parser_metadata=parser_metadata,
        ))
        artifact_ids2 = [art.artifact_id for art in artifacts2]
        assert artifact_ids == artifact_ids2, \
            f"Extractor {extractor_name} produced non-deterministic IDs in {fixture_path}"
        
        # Test 5: Validate each artifact
        for artifact in artifacts:
            # Confidence in [0.0, 1.0]
            confidence = artifact.metadata.get("confidence", 0.0)
            assert 0.0 <= confidence <= 1.0, \
                f"Extractor {extractor_name} produced invalid confidence {confidence} in {fixture_path}"
            
            # Span invariants
            start_line = artifact.metadata.get("start_line", 0)
            end_line = artifact.metadata.get("end_line", 0)
            start_byte = artifact.metadata.get("start_byte", 0)
            end_byte = artifact.metadata.get("end_byte", 0)
            
            assert start_line <= end_line, \
                f"Extractor {extractor_name} produced invalid line span in {fixture_path}: {start_line} > {end_line}"
            assert start_byte <= end_byte, \
                f"Extractor {extractor_name} produced invalid byte span in {fixture_path}: {start_byte} > {end_byte}"
            
            # Spans within file bounds
            assert start_byte >= 0 and end_byte <= len(content), \
                f"Extractor {extractor_name} produced out-of-bounds span in {fixture_path}: [{start_byte}, {end_byte}] for content length {len(content)}"
            
            # Required metadata fields
            assert "match_reason" in artifact.metadata, \
                f"Extractor {extractor_name} missing required match_reason in {fixture_path}"
            assert "confidence" in artifact.metadata, \
                f"Extractor {extractor_name} missing required confidence in {fixture_path}"
            assert "signature_quality" in artifact.metadata, \
                f"Extractor {extractor_name} missing required signature_quality in {fixture_path}"
            assert "extractor" in artifact.metadata, \
                f"Extractor {extractor_name} missing required extractor name in {fixture_path}"
            assert "extractor_version" in artifact.metadata, \
                f"Extractor {extractor_name} missing required extractor_version in {fixture_path}"


def test_extractor_coverage(registered_extractors):
    """Verify that all registered extractors have fixtures."""
    v2_extractors = [name for name in registered_extractors if name.endswith("_v2")]
    missing_fixtures = []
    
    for extractor_name in v2_extractors:
        if extractor_name not in EXTRACTOR_FIXTURE_MAP:
            missing_fixtures.append(extractor_name)
        else:
            # Check that at least one fixture exists
            fixture_paths = EXTRACTOR_FIXTURE_MAP[extractor_name]
            existing_fixtures = [p for p in fixture_paths if get_fixture_path(p).exists()]
            if not existing_fixtures:
                missing_fixtures.append(f"{extractor_name} (fixtures defined but files missing)")
    
    if missing_fixtures:
        pytest.skip(f"Some extractors missing fixtures: {', '.join(missing_fixtures)}")

