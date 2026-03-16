"""GraphQL SDL v3: Spec-driven CST extractor."""

import re
from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3
from ragchunk.extractors.cst.block_slicer import BlockSlicer


class GraphQLSDLV3Extractor(CSTArtifactExtractor):
    """GraphQL SDL v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - graphql_type
    - graphql_query
    - graphql_mutation
    - graphql_schema
    """

    def __init__(self):
        """Initialize GraphQL SDL v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="graphql_sdl_v3",
            framework="graphql",
            language="graphql",
            version="3.0.0",
            description="GraphQL SDL extractor (Spec v3)",
            file_globs_include=["**/*.graphql"],
            content_indicators_any=["type ", "schema {", "query", "mutation"],
            min_indicator_hits=1,
            matchers=[
                # GraphQL Types
                MatcherSpecV3(
                    id="graphql_type",
                    artifact_type="graphql_type",
                    patterns=[
                        RegexPatternV3(
                            regex=r"type\s+(?P<type_name>\w+)\s*\{",
                            flags=["MULTILINE"],
                            captures={"type_name": "type_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="graphql",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "type_name": FieldSpecV3(
                            source="capture",
                            value="type_name"
                        )
                    },
                    signature=TemplateSpecV3(template="type:${type_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::type.${type_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # GraphQL Schema
                MatcherSpecV3(
                    id="graphql_schema",
                    artifact_type="graphql_schema",
                    patterns=[
                        RegexPatternV3(
                            regex=r"schema\s*\{",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="graphql",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={},
                    signature=TemplateSpecV3(template="schema:root"),
                    symbol_path=TemplateSpecV3(template="${file_path}::schema"),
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
                default_confidence=0.90,
                default_priority=1
            )
        )
        self.runner = SpecRunnerV3(self.spec)
        self.slicer = BlockSlicer()

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains GraphQL SDL."""
        if not file_path.endswith(".graphql"):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract GraphQL artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process to set correct artifact types for Query/Mutation
        for artifact in raw_artifacts:
            if artifact.artifact_type == "graphql_type":
                type_name = artifact.metadata.get("type_name", "")
                if type_name == "Query":
                    artifact.artifact_type = "graphql_query"
                elif type_name == "Mutation":
                    artifact.artifact_type = "graphql_mutation"
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return ["graphql_type", "graphql_query", "graphql_mutation", "graphql_schema"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

