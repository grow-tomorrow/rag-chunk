"""Pydantic v3: Spec-driven CST extractor."""

from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class PydanticV3Extractor(CSTArtifactExtractor):
    """Pydantic v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - pydantic_model
    - pydantic_validator
    """

    def __init__(self):
        """Initialize Pydantic v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="pydantic_v3",
            framework="pydantic",
            language="python",
            version="3.0.0",
            description="Pydantic extractor (Spec v3)",
            file_globs_include=["**/*.py"],
            content_indicators_any=["pydantic", "BaseModel", "@validator"],
            min_indicator_hits=1,
            matchers=[
                # Pydantic Models
                MatcherSpecV3(
                    id="pydantic_model",
                    artifact_type="pydantic_model",
                    patterns=[
                        RegexPatternV3(
                            regex=r"class\s+(?P<model_name>\w+)\s*\([^)]*BaseModel",
                            flags=["MULTILINE"],
                            captures={"model_name": "model_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="python",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="python_expand_block_by_indent")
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
                ),
                # Pydantic Validators
                MatcherSpecV3(
                    id="pydantic_validator",
                    artifact_type="pydantic_validator",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@validator\s*\(\s*['\"](?P<field_name>[^'\"]+)['\"]\s*\)",
                            flags=["MULTILINE"],
                            captures={"field_name": "field_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="python",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="python_expand_decorator_stack"),
                            AnchorStepV3(op="python_expand_to_next_def_or_class"),
                            AnchorStepV3(op="python_expand_block_by_indent")
                        ]
                    ),
                    fields={
                        "field_name": FieldSpecV3(
                            source="capture",
                            value="field_name"
                        )
                    },
                    signature=TemplateSpecV3(template="validator:${field_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::validator.${field_name}"),
                    confidence=ConfidenceSpecV3(base=0.90)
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
                default_confidence=0.90,
                default_priority=1
            )
        )
        self.runner = SpecRunnerV3(self.spec)

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Pydantic code."""
        if not file_path.endswith(".py"):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract Pydantic artifacts."""
        yield from self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata)

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

