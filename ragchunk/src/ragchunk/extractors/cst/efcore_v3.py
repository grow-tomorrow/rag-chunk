"""Entity Framework Core v3: Spec-driven CST extractor."""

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


class EFCoreV3Extractor(CSTArtifactExtractor):
    """EF Core v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - ef_dbcontext
    - ef_entity
    """

    def __init__(self):
        """Initialize EF Core v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="efcore_v3",
            framework="efcore",
            language="c_sharp",
            version="3.0.0",
            description="Entity Framework Core extractor (Spec v3)",
            file_globs_include=["**/*.cs"],
            content_indicators_any=[": DbContext", "DbSet<", "Microsoft.EntityFrameworkCore"],
            min_indicator_hits=1,
            matchers=[
                # EF Core DbContext
                MatcherSpecV3(
                    id="ef_dbcontext",
                    artifact_type="ef_dbcontext",
                    patterns=[
                        RegexPatternV3(
                            regex=r"class\s+(?P<context_name>\w+)\s*:\s*DbContext",
                            flags=["MULTILINE"],
                            captures={"context_name": "context_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="c_sharp",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "context_name": FieldSpecV3(
                            source="capture",
                            value="context_name"
                        )
                    },
                    signature=TemplateSpecV3(template="dbcontext:${context_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${context_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # EF Core Entities (via [Key] attribute)
                MatcherSpecV3(
                    id="ef_entity",
                    artifact_type="ef_entity",
                    patterns=[
                        RegexPatternV3(
                            regex=r"\[Key\]",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="c_sharp",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={},
                    signature=TemplateSpecV3(template="entity:unknown"),
                    confidence=ConfidenceSpecV3(base=0.70)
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
        """Check if file contains EF Core code."""
        if not file_path.endswith(".cs"):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract EF Core artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process entities to find the class after the [Key] attribute
        for artifact in raw_artifacts:
            if artifact.artifact_type == "ef_entity":
                attr_pos = artifact.metadata.get("start_byte", 0)
                
                # Find the class after the attribute
                class_match = re.search(r"^\s*class\s+(\w+)", content[attr_pos:], re.MULTILINE)
                if class_match:
                    class_name = class_match.group(1)
                    class_start = attr_pos + class_match.start()
                    class_end = self.slicer.brace_find_block_end(content, class_start)
                    
                    # Update artifact to include the class
                    artifact.metadata["start_byte"] = class_start
                    artifact.metadata["end_byte"] = class_end
                    artifact.metadata["start_line"] = content[:class_start].count("\n") + 1
                    artifact.metadata["end_line"] = content[:class_end].count("\n") + 1
                    artifact.content = content[class_start:class_end]
                    artifact.metadata["entity_name"] = class_name
                    artifact.metadata["signature"] = f"entity:{class_name}"
                    artifact.metadata["confidence"] = 0.95
                    
                    if artifact.metadata.get("symbol_path"):
                        artifact.metadata["symbol_path"] = f"{file_path}::{class_name}" if file_path else None
                else:
                    continue  # Skip if no class found
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

