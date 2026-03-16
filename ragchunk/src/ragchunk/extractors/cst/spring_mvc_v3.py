"""Spring MVC v3: Spec-driven CST extractor."""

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


class SpringMVCV3Extractor(CSTArtifactExtractor):
    """Spring MVC v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - spring_endpoint
    """

    def __init__(self):
        """Initialize Spring MVC v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="spring_mvc_v3",
            framework="spring_mvc",
            language="java",
            version="3.0.0",
            description="Spring MVC extractor (Spec v3)",
            file_globs_include=["**/*.java"],
            content_indicators_any=["@RequestMapping", "@GetMapping", "@PostMapping", "org.springframework.web"],
            min_indicator_hits=1,
            matchers=[
                # Spring MVC Endpoints
                MatcherSpecV3(
                    id="spring_endpoint",
                    artifact_type="spring_endpoint",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@(?P<http_method>Get|Post|Put|Delete|Patch)Mapping\s*(?:\([^)]*\))?",
                            flags=["MULTILINE"],
                            captures={"http_method": "http_method"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="java",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={
                        "http_method": FieldSpecV3(
                            source="capture",
                            value="http_method"
                        )
                    },
                    signature=TemplateSpecV3(template="endpoint:unknown"),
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
        """Check if file contains Spring MVC code."""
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
        """Extract Spring MVC artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process endpoints to find the method after the annotation
        for artifact in raw_artifacts:
            if artifact.artifact_type == "spring_endpoint":
                http_method = artifact.metadata.get("http_method", "")
                method_type = http_method.upper()
                attr_pos = artifact.metadata.get("start_byte", 0)
                
                # Find the method after the annotation
                method_match = re.search(r"^\s*(?:public\s+)?(?:.*?)\s+(\w+)\s*\(", content[attr_pos:], re.MULTILINE)
                if method_match:
                    method_name = method_match.group(1)
                    method_start = attr_pos + method_match.start()
                    method_end = self.slicer.brace_find_block_end(content, method_start)
                    
                    # Update artifact to include the method
                    artifact.metadata["start_byte"] = method_start
                    artifact.metadata["end_byte"] = method_end
                    artifact.metadata["start_line"] = content[:method_start].count("\n") + 1
                    artifact.metadata["end_line"] = content[:method_end].count("\n") + 1
                    artifact.content = content[method_start:method_end]
                    artifact.metadata["method"] = method_type
                    artifact.metadata["method_name"] = method_name
                    artifact.metadata["signature"] = f"{method_type}:{method_name}"
                    artifact.metadata["confidence"] = 0.9
                    
                    if artifact.metadata.get("symbol_path"):
                        artifact.metadata["symbol_path"] = f"{file_path}::{method_name}" if file_path else None
                else:
                    continue  # Skip if no method found
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

