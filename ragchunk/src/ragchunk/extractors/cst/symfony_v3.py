"""Symfony v3: Spec-driven CST extractor."""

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


class SymfonyV3Extractor(CSTArtifactExtractor):
    """Symfony v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - symfony_route
    - symfony_controller
    - symfony_entity
    """

    def __init__(self):
        """Initialize Symfony v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="symfony_v3",
            framework="symfony",
            language="php",
            version="3.0.0",
            description="Symfony extractor (Spec v3)",
            file_globs_include=["**/*.php"],
            content_indicators_any=["#[Route", "AbstractController", "#[ORM\\Entity]", "Symfony"],
            min_indicator_hits=1,
            matchers=[
                # Symfony Routes
                MatcherSpecV3(
                    id="symfony_route",
                    artifact_type="symfony_route",
                    patterns=[
                        RegexPatternV3(
                            regex=r"#\[Route\s*\(\s*['\"](?P<path>[^'\"]+)['\"]",
                            flags=["MULTILINE"],
                            captures={"path": "path"}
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
                        "path": FieldSpecV3(
                            source="capture",
                            value="path"
                        )
                    },
                    signature=TemplateSpecV3(template="route:${path}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::route.${path}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Symfony Controllers
                MatcherSpecV3(
                    id="symfony_controller",
                    artifact_type="symfony_controller",
                    patterns=[
                        RegexPatternV3(
                            regex=r"class\s+(?P<controller_name>\w+Controller)\s+extends\s+AbstractController",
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
                # Symfony Entities
                MatcherSpecV3(
                    id="symfony_entity",
                    artifact_type="symfony_entity",
                    patterns=[
                        RegexPatternV3(
                            regex=r"#\[ORM\\Entity\]",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="php",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={},
                    signature=TemplateSpecV3(template="entity:unknown"),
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
        self.slicer = BlockSlicer()

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Symfony code."""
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
        """Extract Symfony artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process routes and entities to find associated classes/functions
        for artifact in raw_artifacts:
            if artifact.artifact_type == "symfony_route":
                # Find the function after the Route attribute
                route_pos = artifact.metadata.get("start_byte", 0)
                func_match = re.search(r"^\s*(?:public\s+)?function\s+(\w+)\s*\(", content[route_pos:], re.MULTILINE)
                if func_match:
                    func_name = func_match.group(1)
                    func_start = route_pos + func_match.start()
                    func_end = self.slicer.brace_find_block_end(content, func_start)
                    
                    # Update artifact to include the function
                    artifact.metadata["start_byte"] = func_start
                    artifact.metadata["end_byte"] = func_end
                    artifact.metadata["start_line"] = content[:func_start].count("\n") + 1
                    artifact.metadata["end_line"] = content[:func_end].count("\n") + 1
                    artifact.content = content[func_start:func_end]
                    artifact.metadata["method"] = func_name
                    if artifact.metadata.get("symbol_path"):
                        path = artifact.metadata.get("path", "")
                        artifact.metadata["symbol_path"] = f"{file_path}::route.{path}" if file_path else None
            
            elif artifact.artifact_type == "symfony_entity":
                # Find the class after the Entity attribute
                entity_pos = artifact.metadata.get("start_byte", 0)
                class_match = re.search(r"^\s*class\s+(\w+)", content[entity_pos:], re.MULTILINE)
                if class_match:
                    class_name = class_match.group(1)
                    class_start = entity_pos + class_match.start()
                    class_end = self.slicer.brace_find_block_end(content, class_start)
                    
                    # Update artifact to include the class
                    artifact.metadata["start_byte"] = class_start
                    artifact.metadata["end_byte"] = class_end
                    artifact.metadata["start_line"] = content[:class_start].count("\n") + 1
                    artifact.metadata["end_line"] = content[:class_end].count("\n") + 1
                    artifact.content = content[class_start:class_end]
                    artifact.metadata["signature"] = f"entity:{class_name}"
                    artifact.metadata["entity_name"] = class_name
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

