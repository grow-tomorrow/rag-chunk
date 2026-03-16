"""Spring Boot v3: Spec-driven CST extractor."""

from typing import Iterator, List, Dict, Any

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3,
    ConfidenceSpecV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class SpringBootV3Extractor(CSTArtifactExtractor):
    """Extract Spring Boot artifacts using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - spring_controller
    - spring_service
    - spring_repository
    """

    def __init__(self):
        """Initialize Spring Boot extractor."""
        self.spec = ExtractorSpecV3(
            name="spring_boot_v3",
            framework="spring_boot",
            language="java",
            version="3.0.0",
            description="Extracts Spring Boot controllers, services, and repositories using Spec v3.",
            file_globs_include=["**/*.java"],
            content_indicators_any=["@RestController", "@Service", "@Repository", "org.springframework"],
            min_indicator_hits=1,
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
                default_priority=1,
            ),
            matchers=[
                MatcherSpecV3(
                    id="spring_controller",
                    artifact_type="spring_controller",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@RestController",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="java",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="java_expand_to_class_after_annotation"),
                        ]
                    ),
                    fields={
                        "controller_name": FieldSpecV3(source="derive", value="java_class_name"),
                    },
                    signature=TemplateSpecV3(
                        template="controller:${controller_name}"
                    ),
                    symbol_path=TemplateSpecV3(
                        template="${file_path}::${controller_name}"
                    )
                ),
                MatcherSpecV3(
                    id="spring_service",
                    artifact_type="spring_service",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@Service",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="java",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="java_expand_to_class_after_annotation"),
                        ]
                    ),
                    fields={
                        "service_name": FieldSpecV3(source="derive", value="java_class_name"),
                    },
                    signature=TemplateSpecV3(
                        template="service:${service_name}"
                    ),
                    symbol_path=TemplateSpecV3(
                        template="${file_path}::${service_name}"
                    )
                ),
                MatcherSpecV3(
                    id="spring_repository",
                    artifact_type="spring_repository",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@Repository",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="java",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="java_expand_to_class_after_annotation"),
                        ]
                    ),
                    fields={
                        "repository_name": FieldSpecV3(source="derive", value="java_class_name"),
                    },
                    signature=TemplateSpecV3(
                        template="repository:${repository_name}"
                    ),
                    symbol_path=TemplateSpecV3(
                        template="${file_path}::${repository_name}"
                    )
                )
            ]
        )
        self.runner = SpecRunnerV3(self.spec)

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Spring Boot code."""
        if not file_path.endswith(".java"):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self, source_ref: SourceRef, file_path: str, content: str, parser_metadata: Dict[str, Any]
    ) -> Iterator[Artifact]:
        """Extract Spring Boot artifacts."""
        yield from self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata)

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return ["spring_controller", "spring_service", "spring_repository"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

