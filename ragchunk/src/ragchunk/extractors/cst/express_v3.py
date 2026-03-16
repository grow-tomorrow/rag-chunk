"""Express v3: Spec-driven CST extractor."""

from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3, TransformV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class ExpressV3Extractor(CSTArtifactExtractor):
    """Express v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - express_route
    """

    def __init__(self):
        """Initialize Express v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="express_v3",
            framework="express",
            language="javascript",
            version="3.0.0",
            description="Express extractor (Spec v3)",
            file_globs_include=["**/*.js", "**/*.ts", "**/*.mjs", "**/*.cjs"],
            content_indicators_any=["express", "router"],
            min_indicator_hits=1,
            matchers=[
                # Express Routes
                MatcherSpecV3(
                    id="express_route",
                    artifact_type="express_route",
                    patterns=[
                        RegexPatternV3(
                            regex=r"(?:app|router|express\(\))\.(?P<method>get|post|put|delete|patch|all)\s*\(\s*['\"](?P<path>[^'\"]+)['\"]\s*,\s*(?P<handler>[^,)]+)\s*\)",
                            flags=["MULTILINE"],
                            captures={"method": "method", "path": "path", "handler": "handler"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="javascript",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="paren_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "method": FieldSpecV3(
                            source="capture",
                            value="method",
                            transforms=[TransformV3(name="upper")]
                        ),
                        "path": FieldSpecV3(
                            source="capture",
                            value="path"
                        ),
                        "handler": FieldSpecV3(
                            source="capture",
                            value="handler",
                            transforms=[TransformV3(name="strip")]
                        )
                    },
                    signature=TemplateSpecV3(template="${method}:${path}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::route.${path}"),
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
        """Check if file contains Express code."""
        if not file_path.endswith((".js", ".ts", ".mjs", ".cjs")):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract Express artifacts."""
        yield from self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata)

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

