"""Tests for SpecRunnerV3."""

import unittest
from ragchunk.core.types import SourceRef, Artifact
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3,
    ConfidenceSpecV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3

class TestSpecRunnerV3(unittest.TestCase):
    
    def test_gating(self):
        spec = ExtractorSpecV3(
            name="test", framework="test", language="test", version="1", matchers=[],
            file_globs_include=["*.py"],
            file_globs_exclude=["ignore.py"],
            content_indicators_any=["FOO", "BAR"],
            min_indicator_hits=1
        )
        runner = SpecRunnerV3(spec)
        
        # Glob include
        self.assertTrue(runner.supports_file("file.py", "FOO"))
        self.assertFalse(runner.supports_file("file.txt", "FOO"))
        
        # Glob exclude
        self.assertFalse(runner.supports_file("ignore.py", "FOO"))
        
        # Indicators
        self.assertTrue(runner.supports_file("file.py", "FOO content"))
        self.assertTrue(runner.supports_file("file.py", "BAR content"))
        self.assertFalse(runner.supports_file("file.py", "BAZ content"))

    def test_basic_extraction(self):
        spec = ExtractorSpecV3(
            name="test", framework="test", language="test", version="1",
            matchers=[
                MatcherSpecV3(
                    id="m1", artifact_type="type1",
                    patterns=[RegexPatternV3(regex=r"func\s+(?P<name>\w+)", captures={"name": "name"})],
                    anchor=AnchorSpecV3(language="test", steps=[
                        AnchorStepV3(op="rebase_to_match_start"), 
                        AnchorStepV3(op="expand_to_line_end")
                    ]),
                    fields={"name": FieldSpecV3(source="capture", value="name")},
                    signature=TemplateSpecV3(template="${name}"),
                    confidence=ConfidenceSpecV3(base=0.9)
                )
            ]
        )
        runner = SpecRunnerV3(spec)
        content = "func MyFunc\nfunc OtherFunc"
        source_ref = SourceRef(path="file.py")
        artifacts = list(runner.extract_artifacts(source_ref, "file.py", content, {}))
        
        self.assertEqual(len(artifacts), 2)
        self.assertEqual(artifacts[0].metadata["signature"], "MyFunc")
        self.assertEqual(artifacts[1].metadata["signature"], "OtherFunc")
        self.assertEqual(artifacts[0].metadata["confidence"], 0.9)

    def test_dedupe(self):
        spec = ExtractorSpecV3(
            name="test", framework="test", language="test", version="1",
            dedupe=DedupePolicyV3(key_fields=["signature"], keep="highest_confidence"),
            matchers=[
                MatcherSpecV3(
                    id="m1", artifact_type="type1",
                    patterns=[RegexPatternV3(regex=r"A")],
                    anchor=AnchorSpecV3(language="test", steps=[AnchorStepV3(op="expand_to_line_end")]),
                    fields={},
                    signature=TemplateSpecV3(template="sig"),
                    confidence=ConfidenceSpecV3(base=0.5)
                ),
                MatcherSpecV3(
                    id="m2", artifact_type="type1",
                    patterns=[RegexPatternV3(regex=r"A")],
                    anchor=AnchorSpecV3(language="test", steps=[AnchorStepV3(op="expand_to_line_end")]),
                    fields={},
                    signature=TemplateSpecV3(template="sig"),
                    confidence=ConfidenceSpecV3(base=0.9)
                )
            ]
        )
        runner = SpecRunnerV3(spec)
        content = "A" # Both matchers match "A"
        source_ref = SourceRef(path="file.py")
        artifacts = list(runner.extract_artifacts(source_ref, "file.py", content, {}))
        
        self.assertEqual(len(artifacts), 1)
        self.assertEqual(artifacts[0].metadata["confidence"], 0.9)

    def test_overlap(self):
        spec = ExtractorSpecV3(
            name="test", framework="test", language="test", version="1",
            overlap=OverlapPolicyV3(mode="keep_best_by_priority_then_confidence"),
            matchers=[
                MatcherSpecV3(
                    id="m1", artifact_type="type1",
                    patterns=[RegexPatternV3(regex=r"AAA")],
                    anchor=AnchorSpecV3(language="test", steps=[]), # matches AAA
                    fields={}, signature=TemplateSpecV3(template="sig1"), confidence=ConfidenceSpecV3(base=0.5), priority=1
                ),
                MatcherSpecV3(
                    id="m2", artifact_type="type2",
                    patterns=[RegexPatternV3(regex=r"A")],
                    anchor=AnchorSpecV3(language="test", steps=[]), # matches A
                    fields={}, signature=TemplateSpecV3(template="sig2"), confidence=ConfidenceSpecV3(base=0.6), priority=2
                )
            ]
        )
        runner = SpecRunnerV3(spec)
        content = "AAA"
        # m1 matches AAA (0-3), priority 1
        # m2 matches A (0-1), (1-2), (2-3), priority 2
        # m2 should win overlaps because priority 2 > 1
        
        source_ref = SourceRef(path="file.py")
        artifacts = list(runner.extract_artifacts(source_ref, "file.py", content, {}))
        
        # Verify
        sigs = sorted([a.metadata["signature"] for a in artifacts])
        self.assertEqual(sigs, ["sig2", "sig2", "sig2"])

    def test_anchor_pipeline_python(self):
        # Test python decorator stack -> def
        spec = ExtractorSpecV3(
            name="test", framework="test", language="python", version="1",
            matchers=[
                MatcherSpecV3(
                    id="route", artifact_type="route",
                    patterns=[RegexPatternV3(regex=r"@app\.get")],
                    anchor=AnchorSpecV3(language="python", steps=[
                        AnchorStepV3(op="rebase_to_match_start"),
                        AnchorStepV3(op="python_expand_decorator_stack"),
                        AnchorStepV3(op="python_expand_to_next_def_or_class"),
                        AnchorStepV3(op="python_expand_block_by_indent") 
                    ]),
                    fields={}, signature=TemplateSpecV3(template="sig"), confidence=ConfidenceSpecV3(base=1.0)
                )
            ]
        )
        runner = SpecRunnerV3(spec)
        content = """
@other
@app.get
def foo():
    pass
"""
        # Strip initial newline to fix indentation logic if any
        content = content.strip()
        
        source_ref = SourceRef(path="file.py")
        artifacts = list(runner.extract_artifacts(source_ref, "file.py", content, {}))
        self.assertEqual(len(artifacts), 1)
        art = artifacts[0]
        self.assertTrue(art.content.startswith("@other"))
        self.assertTrue(art.content.strip().endswith("pass"))

    def test_vue_preprocessor(self):
        spec = ExtractorSpecV3(
            name="vue", framework="vue", language="vue", version="1",
            preprocess={"type": "vue_script_block"},
            matchers=[
                MatcherSpecV3(
                    id="m1", artifact_type="type1",
                    patterns=[RegexPatternV3(regex=r"const\s+x")],
                    anchor=AnchorSpecV3(language="js", steps=[AnchorStepV3(op="expand_to_line_end")]),
                    fields={}, signature=TemplateSpecV3(template="sig"), confidence=ConfidenceSpecV3(base=1.0)
                )
            ]
        )
        runner = SpecRunnerV3(spec)
        content = """<template></template>
<script>
const x = 1;
</script>"""
        source_ref = SourceRef(path="file.vue")
        artifacts = list(runner.extract_artifacts(source_ref, "file.vue", content, {}))
        
        self.assertEqual(len(artifacts), 1)
        # "const x = 1;" is on line 3.
        self.assertEqual(artifacts[0].metadata["start_line"], 3)

    def test_ts_class_anchor(self):
         spec = ExtractorSpecV3(
            name="ts", framework="ts", language="ts", version="1",
            matchers=[
                MatcherSpecV3(
                    id="m1", artifact_type="class",
                    patterns=[RegexPatternV3(regex=r"@Decorator")],
                    anchor=AnchorSpecV3(language="ts", steps=[AnchorStepV3(op="ts_expand_to_exported_class_after_decorator")]),
                    fields={}, signature=TemplateSpecV3(template="sig"), confidence=ConfidenceSpecV3(base=1.0)
                )
            ]
        )
         runner = SpecRunnerV3(spec)
         content = """
@Decorator
export class MyClass {
  method() {}
}
"""
         artifacts = list(runner.extract_artifacts(SourceRef(path="f.ts"), "f.ts", content, {}))
         self.assertEqual(len(artifacts), 1)
         self.assertTrue("export class MyClass" in artifacts[0].content)
         self.assertTrue("}" in artifacts[0].content)

if __name__ == '__main__':
    unittest.main()
