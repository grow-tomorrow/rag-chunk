"""Svelte v3: Spec-driven CST extractor."""

from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class SvelteV3Extractor(CSTArtifactExtractor):
    """Svelte v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - svelte_component
    """

    def __init__(self):
        """Initialize Svelte v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="svelte_v3",
            framework="svelte",
            language="svelte",
            version="3.0.0",
            description="Svelte extractor (Spec v3)",
            file_globs_include=["**/*.svelte"],
            content_indicators_any=["<script"],
            min_indicator_hits=1,
            preprocess={
                "type": "svelte_script_block"
            },
            matchers=[
                # Svelte Components (matches entire script block content)
                MatcherSpecV3(
                    id="svelte_component",
                    artifact_type="svelte_component",
                    patterns=[
                        RegexPatternV3(
                            regex=r"^.*$",  # Match all content in preprocessed script block
                            flags=["DOTALL"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="javascript",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={},
                    signature=TemplateSpecV3(template="svelte_component"),
                    symbol_path=TemplateSpecV3(template="${file_path}::component"),
                    confidence=ConfidenceSpecV3(base=0.95)
                )
            ],
            dedupe=DedupePolicyV3(
                key_fields=["artifact_type", "signature"],
                keep="highest_confidence"
            ),
            overlap=OverlapPolicyV3(
                mode="keep_best_by_priority_then_confidence",
                prefer_larger_span=True
            ),
            defaults=SpecDefaultsV3(
                default_confidence=0.95,
                default_priority=1
            )
        )
        self.runner = SpecRunnerV3(self.spec)

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Svelte code."""
        if not file_path.endswith(".svelte"):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract Svelte artifacts."""
        # Svelte uses preprocessing to extract script blocks
        # The runner will handle the preprocessing
        yield from self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata)

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

