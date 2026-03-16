"""Tests using pathological fixtures to verify slicer robustness."""

import pytest
from pathlib import Path
from ragchunk.core.types import SourceRef
from ragchunk.extractors.cst.block_slicer import BlockSlicer
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3

FIXTURES_DIR = Path(__file__).parent.parent.parent / "fixtures"

class TestPathologicalFixtures:
    
    def test_python_pathological_fixture(self):
        """Test Python extractor against pathological fixture."""
        fixture_path = FIXTURES_DIR / "ast" / "pathological_python.py"
        with open(fixture_path, "r") as f:
            content = f.read()
            
        # Define a minimal spec that targets the function via decorator
        # NOTE: We match on the first decorator because scanning BACKWARDS 
        # for multi-line decorators (like @baz) is not supported by BlockSlicer 
        # and is generally brittle in regex/CST approaches.
        # The standard V3 pattern is to match on the decorator.
        spec = ExtractorSpecV3(
            name="test_py", framework="test", language="python", version="1",
            matchers=[
                MatcherSpecV3(
                    id="func", artifact_type="function",
                    patterns=[RegexPatternV3(regex=r"@foo")],
                    anchor=AnchorSpecV3(
                        language="python",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="python_expand_decorator_stack"),
                            AnchorStepV3(op="python_expand_to_next_def_or_class"),
                            AnchorStepV3(op="python_expand_block_by_indent")
                        ]
                    ),
                    fields={}, signature=TemplateSpecV3(template="func")
                )
            ]
        )
        
        runner = SpecRunnerV3(spec)
        artifacts = list(runner.extract_artifacts(SourceRef(path=str(fixture_path)), str(fixture_path), content, {}))
        
        assert len(artifacts) == 1
        art = artifacts[0]
        # Check start (decorator)
        assert art.content.strip().startswith("@foo")
        # Check end (return False)
        assert "return False" in art.content
        # Check exclusion (next_function should NOT be in content)
        assert "def next_function" not in art.content

    def test_js_pathological_fixture(self):
        """Test JS brace slicing against pathological fixture."""
        fixture_path = FIXTURES_DIR / "ast" / "pathological_js.js"
        with open(fixture_path, "r") as f:
            content = f.read()
            
        spec = ExtractorSpecV3(
            name="test_js", framework="test", language="javascript", version="1",
            matchers=[
                MatcherSpecV3(
                    id="cls", artifact_type="class",
                    patterns=[RegexPatternV3(regex=r"export\s+class\s+PathologicalClass")],
                    anchor=AnchorSpecV3(
                        language="javascript",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            # Find first '{' and expand
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={}, signature=TemplateSpecV3(template="cls")
                )
            ]
        )
        
        runner = SpecRunnerV3(spec)
        artifacts = list(runner.extract_artifacts(SourceRef(path=str(fixture_path)), str(fixture_path), content, {}))
        
        assert len(artifacts) == 1
        art = artifacts[0]
        # Content should include the class definition
        assert "export class PathologicalClass" in art.content
        # Should include the closing brace
        assert art.content.strip().endswith("}")
        # Should NOT include nextFunction
        assert "function nextFunction" not in art.content

    def test_vue_setup_only_fixture(self):
        """Test Vue extractor with <script setup> only."""
        fixture_path = FIXTURES_DIR / "vue" / "pathological_setup_only.vue"
        with open(fixture_path, "r") as f:
            content = f.read()
            
        # Use the V3 Vue extractor logic (mocked via spec)
        spec = ExtractorSpecV3(
            name="test_vue", framework="vue", language="vue", version="1",
            preprocess={"type": "vue_script_block"},
            matchers=[
                MatcherSpecV3(
                    id="composable", artifact_type="composable",
                    patterns=[RegexPatternV3(
                        regex=r"function\s+(?P<name>use\w+)",
                        captures={"name": "name"}
                    )],
                    anchor=AnchorSpecV3(
                        language="javascript",
                        steps=[
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={"name": FieldSpecV3(source="capture", value="name")},
                    signature=TemplateSpecV3(template="${name}")
                )
            ]
        )
        
        runner = SpecRunnerV3(spec)
        artifacts = list(runner.extract_artifacts(SourceRef(path=str(fixture_path)), str(fixture_path), content, {}))
        
        assert len(artifacts) == 1
        assert artifacts[0].metadata["signature"] == "useComposable"
        # Check line number is relative to file start, not script block start
        # <script setup> is on line 7. function useComposable is on line 13.
        assert artifacts[0].metadata["start_line"] == 13

