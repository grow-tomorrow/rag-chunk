"""Schema v3: Spec-driven CST extractor for Zod, Joi, TypeBox."""

from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class SchemaV3Extractor(CSTArtifactExtractor):
    """Schema v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - zod_schema
    - joi_schema
    - typebox_schema
    """

    def __init__(self):
        """Initialize Schema v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="schema_v3",
            framework="schema",
            language="typescript",
            version="3.0.0",
            description="Schema extractor (Spec v3) for Zod, Joi, TypeBox",
            file_globs_include=["**/*.ts", "**/*.js"],
            content_indicators_any=["z.object", "Joi.object", "Type.Object"],
            min_indicator_hits=1,
            matchers=[
                # Zod Schemas
                MatcherSpecV3(
                    id="zod_schema",
                    artifact_type="zod_schema",
                    patterns=[
                        RegexPatternV3(
                            regex=r"(?P<schema_name>\w+)\s*=\s*z\.object\s*\(",
                            flags=["MULTILINE"],
                            captures={"schema_name": "schema_name"}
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
                        "schema_name": FieldSpecV3(
                            source="capture",
                            value="schema_name"
                        )
                    },
                    signature=TemplateSpecV3(template="zod_schema:${schema_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${schema_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Joi Schemas
                MatcherSpecV3(
                    id="joi_schema",
                    artifact_type="joi_schema",
                    patterns=[
                        RegexPatternV3(
                            regex=r"(?P<schema_name>\w+)\s*=\s*Joi\.object\s*\(",
                            flags=["MULTILINE"],
                            captures={"schema_name": "schema_name"}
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
                        "schema_name": FieldSpecV3(
                            source="capture",
                            value="schema_name"
                        )
                    },
                    signature=TemplateSpecV3(template="joi_schema:${schema_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${schema_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # TypeBox Schemas
                MatcherSpecV3(
                    id="typebox_schema",
                    artifact_type="typebox_schema",
                    patterns=[
                        RegexPatternV3(
                            regex=r"(?P<schema_name>\w+)\s*=\s*Type\.Object\s*\(",
                            flags=["MULTILINE"],
                            captures={"schema_name": "schema_name"}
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
                        "schema_name": FieldSpecV3(
                            source="capture",
                            value="schema_name"
                        )
                    },
                    signature=TemplateSpecV3(template="typebox_schema:${schema_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${schema_name}"),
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
        """Check if file contains schema definitions."""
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
        """Extract schema artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process to add library metadata
        for artifact in raw_artifacts:
            if artifact.artifact_type == "zod_schema":
                artifact.metadata["library"] = "zod"
                artifact.metadata["framework"] = "zod"
            elif artifact.artifact_type == "joi_schema":
                artifact.metadata["library"] = "joi"
                artifact.metadata["framework"] = "joi"
            elif artifact.artifact_type == "typebox_schema":
                artifact.metadata["library"] = "typebox"
                artifact.metadata["framework"] = "typebox"
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

