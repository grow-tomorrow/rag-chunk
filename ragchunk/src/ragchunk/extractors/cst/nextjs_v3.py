"""Next.js v3: Spec-driven CST extractor."""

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


class NextJSV3Extractor(CSTArtifactExtractor):
    """Next.js v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - nextjs_page
    - nextjs_api_route
    - nextjs_server_action
    """

    def __init__(self):
        """Initialize Next.js v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="nextjs_v3",
            framework="nextjs",
            language="typescript",
            version="3.0.0",
            description="Next.js extractor (Spec v3)",
            file_globs_include=["**/*.ts", "**/*.tsx", "**/*.js", "**/*.jsx"],
            content_indicators_any=["next", "getServerSideProps", "use server", "/api/", "page.tsx"],
            min_indicator_hits=1,
            matchers=[
                # Next.js Pages
                MatcherSpecV3(
                    id="nextjs_page",
                    artifact_type="nextjs_page",
                    patterns=[
                        RegexPatternV3(
                            regex=r"export\s+default\s+function\s+(?P<page_name>\w+)",
                            flags=["MULTILINE"],
                            captures={"page_name": "page_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="javascript",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "page_name": FieldSpecV3(
                            source="capture",
                            value="page_name"
                        )
                    },
                    signature=TemplateSpecV3(template="page:${page_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${page_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Next.js API Routes
                MatcherSpecV3(
                    id="nextjs_api_route",
                    artifact_type="nextjs_api_route",
                    patterns=[
                        RegexPatternV3(
                            regex=r"export\s+default\s+function\s+(?P<handler_name>\w+)",
                            flags=["MULTILINE"],
                            captures={"handler_name": "handler_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="javascript",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "handler_name": FieldSpecV3(
                            source="capture",
                            value="handler_name"
                        )
                    },
                    signature=TemplateSpecV3(template="api_route:${handler_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${handler_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Next.js Server Actions
                MatcherSpecV3(
                    id="nextjs_server_action",
                    artifact_type="nextjs_server_action",
                    patterns=[
                        RegexPatternV3(
                            regex=r"['\"]use\s+server['\"]",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="javascript",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={},
                    signature=TemplateSpecV3(template="server_action:unknown"),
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
        """Check if file contains Next.js code."""
        if not file_path.endswith((".ts", ".tsx", ".js", ".jsx")):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract Next.js artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Determine file type
        is_api_route = "/api/" in file_path or file_path.endswith("route.ts") or file_path.endswith("route.js")
        is_page = "page.tsx" in file_path or "page.ts" in file_path or "page.jsx" in file_path or "page.js" in file_path
        
        # Post-process artifacts
        for artifact in raw_artifacts:
            if artifact.artifact_type == "nextjs_page":
                # Only keep pages if in page files
                if not is_page:
                    continue
            
            elif artifact.artifact_type == "nextjs_api_route":
                # Only keep API routes if in API route files
                if not is_api_route:
                    continue
            
            elif artifact.artifact_type == "nextjs_server_action":
                # Find the function after "use server" directive
                use_server_pos = artifact.metadata.get("start_byte", 0)
                func_match = re.search(r"^\s*export\s+(?:async\s+)?function\s+(\w+)", content[use_server_pos:], re.MULTILINE)
                if func_match:
                    func_name = func_match.group(1)
                    func_start = use_server_pos + func_match.start()
                    # Find the function block end
                    from ragchunk.extractors.cst.block_slicer import BlockSlicer
                    func_end = BlockSlicer.brace_find_block_end(content, func_start)
                    
                    # Update artifact to include the function
                    artifact.metadata["start_byte"] = func_start
                    artifact.metadata["end_byte"] = func_end
                    artifact.metadata["start_line"] = content[:func_start].count("\n") + 1
                    artifact.metadata["end_line"] = content[:func_end].count("\n") + 1
                    artifact.content = content[func_start:func_end]
                    artifact.metadata["signature"] = f"server_action:{func_name}"
                    artifact.metadata["action_name"] = func_name
                    if artifact.metadata.get("symbol_path"):
                        artifact.metadata["symbol_path"] = f"{file_path}::{func_name}" if file_path else None
                else:
                    continue  # Skip if no function found
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

