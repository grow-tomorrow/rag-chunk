"""Spring Data JPA v3: Spec-driven CST extractor."""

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


class SpringJPAV3Extractor(CSTArtifactExtractor):
    """Spring Data JPA v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - jpa_entity
    - jpa_repository
    """

    def __init__(self):
        """Initialize Spring JPA v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="spring_jpa_v3",
            framework="spring_jpa",
            language="java",
            version="3.0.0",
            description="Spring Data JPA extractor (Spec v3)",
            file_globs_include=["**/*.java"],
            content_indicators_any=["@Entity", "JpaRepository", "@Query", "org.springframework.data.jpa"],
            min_indicator_hits=1,
            matchers=[
                # JPA Entities
                MatcherSpecV3(
                    id="jpa_entity",
                    artifact_type="jpa_entity",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@Entity",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="java",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={},
                    signature=TemplateSpecV3(template="entity:unknown"),
                    confidence=ConfidenceSpecV3(base=0.70)
                ),
                # JPA Repositories
                MatcherSpecV3(
                    id="jpa_repository",
                    artifact_type="jpa_repository",
                    patterns=[
                        RegexPatternV3(
                            regex=r"extends\s+JpaRepository<[^>]+>",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="java",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={},
                    signature=TemplateSpecV3(template="repository:unknown"),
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
        """Check if file contains Spring JPA code."""
        if not file_path.endswith(".java"):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract Spring JPA artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process entities to find the class after @Entity
        for artifact in raw_artifacts:
            if artifact.artifact_type == "jpa_entity":
                attr_pos = artifact.metadata.get("start_byte", 0)
                
                # Find the class after the annotation
                class_match = re.search(r"^\s*(?:public\s+)?class\s+(\w+)", content[attr_pos:], re.MULTILINE)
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
            
            elif artifact.artifact_type == "jpa_repository":
                # Find the interface before the extends clause
                attr_pos = artifact.metadata.get("start_byte", 0)
                interface_match = re.search(r"interface\s+(\w+)\s+", content[:attr_pos])
                if interface_match:
                    interface_name = interface_match.group(1)
                    interface_start = interface_match.start()
                    interface_end = self.slicer.brace_find_block_end(content, interface_start)
                    
                    # Update artifact to include the interface
                    artifact.metadata["start_byte"] = interface_start
                    artifact.metadata["end_byte"] = interface_end
                    artifact.metadata["start_line"] = content[:interface_start].count("\n") + 1
                    artifact.metadata["end_line"] = content[:interface_end].count("\n") + 1
                    artifact.content = content[interface_start:interface_end]
                    artifact.metadata["repository_name"] = interface_name
                    artifact.metadata["signature"] = f"repository:{interface_name}"
                    artifact.metadata["confidence"] = 0.95
                    
                    if artifact.metadata.get("symbol_path"):
                        artifact.metadata["symbol_path"] = f"{file_path}::{interface_name}" if file_path else None
                else:
                    continue  # Skip if no interface found
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

