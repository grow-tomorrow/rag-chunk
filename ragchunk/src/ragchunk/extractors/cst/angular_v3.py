"""Angular v3: Spec-driven CST extractor."""

from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class AngularV3Extractor(CSTArtifactExtractor):
    """Angular v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - angular_component
    - angular_service
    - angular_module
    """

    def __init__(self):
        """Initialize Angular v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="angular_v3",
            framework="angular",
            language="typescript",
            version="3.0.0",
            description="Angular extractor (Spec v3)",
            file_globs_include=["**/*.ts", "**/*.js"],
            content_indicators_any=["@angular", "@Component", "@Injectable", "@NgModule"],
            min_indicator_hits=1,
            matchers=[
                # Angular Components
                MatcherSpecV3(
                    id="angular_component",
                    artifact_type="angular_component",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@Component\s*\([^)]+\)",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="typescript",
                        steps=[
                            AnchorStepV3(op="ts_expand_to_exported_class_after_decorator")
                        ]
                    ),
                    fields={
                        "component_name": FieldSpecV3(
                            source="derive",
                            value="exported_class_name"
                        )
                    },
                    signature=TemplateSpecV3(template="component:${component_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${component_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Angular Services
                MatcherSpecV3(
                    id="angular_service",
                    artifact_type="angular_service",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@Injectable\s*\([^)]*\)",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="typescript",
                        steps=[
                            AnchorStepV3(op="ts_expand_to_exported_class_after_decorator")
                        ]
                    ),
                    fields={
                        "service_name": FieldSpecV3(
                            source="derive",
                            value="exported_class_name"
                        )
                    },
                    signature=TemplateSpecV3(template="service:${service_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${service_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Angular Modules
                MatcherSpecV3(
                    id="angular_module",
                    artifact_type="angular_module",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@NgModule\s*\([^)]+\)",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="typescript",
                        steps=[
                            AnchorStepV3(op="ts_expand_to_exported_class_after_decorator")
                        ]
                    ),
                    fields={
                        "module_name": FieldSpecV3(
                            source="derive",
                            value="exported_class_name"
                        )
                    },
                    signature=TemplateSpecV3(template="module:${module_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${module_name}"),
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
        """Check if file contains Angular code."""
        if not file_path.endswith((".ts", ".js")):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract Angular artifacts."""
        yield from self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata)

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

