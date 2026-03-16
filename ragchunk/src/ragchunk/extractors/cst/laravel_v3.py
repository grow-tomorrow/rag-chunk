"""Laravel v3: Spec-driven CST extractor."""

from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3, TransformV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class LaravelV3Extractor(CSTArtifactExtractor):
    """Laravel v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - laravel_route
    - laravel_controller
    - laravel_model
    """

    def __init__(self):
        """Initialize Laravel v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="laravel_v3",
            framework="laravel",
            language="php",
            version="3.0.0",
            description="Laravel extractor (Spec v3)",
            file_globs_include=["**/*.php"],
            content_indicators_any=["Route::", "extends Controller", "extends Model", "Illuminate"],
            min_indicator_hits=1,
            matchers=[
                # Laravel Routes
                MatcherSpecV3(
                    id="laravel_route",
                    artifact_type="laravel_route",
                    patterns=[
                        RegexPatternV3(
                            regex=r"Route::(?P<method>get|post|put|delete|patch)\s*\(\s*['\"](?P<path>[^'\"]+)['\"]\s*,\s*\[(?P<controller>[^\]]+)\]",
                            flags=["MULTILINE"],
                            captures={"method": "method", "path": "path", "controller": "controller"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="php",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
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
                        "controller": FieldSpecV3(
                            source="capture",
                            value="controller",
                            transforms=[TransformV3(name="strip")]
                        )
                    },
                    signature=TemplateSpecV3(template="${method}:${path}:${controller}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::route.${path}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Laravel Controllers
                MatcherSpecV3(
                    id="laravel_controller",
                    artifact_type="laravel_controller",
                    patterns=[
                        RegexPatternV3(
                            regex=r"class\s+(?P<controller_name>\w+Controller)\s+extends\s+Controller",
                            flags=["MULTILINE"],
                            captures={"controller_name": "controller_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="php",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "controller_name": FieldSpecV3(
                            source="capture",
                            value="controller_name"
                        )
                    },
                    signature=TemplateSpecV3(template="controller:${controller_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${controller_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Laravel Models
                MatcherSpecV3(
                    id="laravel_model",
                    artifact_type="laravel_model",
                    patterns=[
                        RegexPatternV3(
                            regex=r"class\s+(?P<model_name>\w+)\s+extends\s+Model",
                            flags=["MULTILINE"],
                            captures={"model_name": "model_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="php",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "model_name": FieldSpecV3(
                            source="capture",
                            value="model_name"
                        )
                    },
                    signature=TemplateSpecV3(template="model:${model_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${model_name}"),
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
        """Check if file contains Laravel code."""
        if not file_path.endswith(".php"):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract Laravel artifacts."""
        yield from self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata)

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

