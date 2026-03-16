"""ASP.NET Core MVC v3: Spec-driven CST extractor."""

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


class ASPNetMVCV3Extractor(CSTArtifactExtractor):
    """ASP.NET Core MVC v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - aspnet_controller
    - aspnet_action
    """

    def __init__(self):
        """Initialize ASP.NET MVC v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="aspnet_mvc_v3",
            framework="aspnet_mvc",
            language="c_sharp",
            version="3.0.0",
            description="ASP.NET Core MVC extractor (Spec v3)",
            file_globs_include=["**/*.cs"],
            content_indicators_any=[": Controller", "[HttpGet]", "[HttpPost]", "Microsoft.AspNetCore.Mvc"],
            min_indicator_hits=1,
            matchers=[
                # ASP.NET MVC Controllers
                MatcherSpecV3(
                    id="aspnet_controller",
                    artifact_type="aspnet_controller",
                    patterns=[
                        RegexPatternV3(
                            regex=r"class\s+(?P<controller_name>\w+Controller)\s*:\s*Controller",
                            flags=["MULTILINE"],
                            captures={"controller_name": "controller_name"}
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
                        "controller_name": FieldSpecV3(
                            source="capture",
                            value="controller_name"
                        )
                    },
                    signature=TemplateSpecV3(template="controller:${controller_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${controller_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # ASP.NET MVC Actions
                MatcherSpecV3(
                    id="aspnet_action",
                    artifact_type="aspnet_action",
                    patterns=[
                        RegexPatternV3(
                            regex=r"\[(?P<http_method>HttpGet|HttpPost|HttpPut|HttpDelete|HttpPatch)\s*(?:\([^)]*\))?\]",
                            flags=["MULTILINE"],
                            captures={"http_method": "http_method"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="c_sharp",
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
                    signature=TemplateSpecV3(template="action:unknown"),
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
        """Check if file contains ASP.NET MVC code."""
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
        """Extract ASP.NET MVC artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process actions to find the method after the HTTP attribute
        for artifact in raw_artifacts:
            if artifact.artifact_type == "aspnet_action":
                http_method = artifact.metadata.get("http_method", "")
                method = http_method.replace("Http", "").upper()
                attr_pos = artifact.metadata.get("start_byte", 0)
                
                # Find the method after the attribute
                method_match = re.search(r"^\s*(?:public\s+)?(?:IActionResult|ActionResult|IResult)\s+(\w+)\s*\(", content[attr_pos:], re.MULTILINE)
                if method_match:
                    func_name = method_match.group(1)
                    func_start = attr_pos + method_match.start()
                    func_end = self.slicer.brace_find_block_end(content, func_start)
                    
                    # Update artifact to include the method
                    artifact.metadata["start_byte"] = func_start
                    artifact.metadata["end_byte"] = func_end
                    artifact.metadata["start_line"] = content[:func_start].count("\n") + 1
                    artifact.metadata["end_line"] = content[:func_end].count("\n") + 1
                    artifact.content = content[func_start:func_end]
                    artifact.metadata["action_name"] = func_name
                    artifact.metadata["method"] = method
                    
                    # Look for Route attribute before this action
                    route_match = re.search(r"\[Route\s*\(\s*['\"]([^'\"]+)['\"]", content[:attr_pos])
                    route = route_match.group(1) if route_match else None
                    
                    if route:
                        artifact.metadata["route"] = route
                        artifact.metadata["signature"] = f"{method}:{route}"
                        artifact.metadata["confidence"] = 0.9
                    else:
                        artifact.metadata["signature"] = f"{method}:{func_name}"
                        artifact.metadata["confidence"] = 0.7
                    
                    if artifact.metadata.get("symbol_path"):
                        artifact.metadata["symbol_path"] = f"{file_path}::action.{func_name}" if file_path else None
                else:
                    continue  # Skip if no method found
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

