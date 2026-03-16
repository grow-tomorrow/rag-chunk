"""React v3: Spec-driven CST extractor."""

from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class ReactV3Extractor(CSTArtifactExtractor):
    """React v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - react_component
    - react_hook
    """

    def __init__(self):
        """Initialize React v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="react_v3",
            framework="react",
            language="typescript",
            version="3.0.0",
            description="React extractor (Spec v3)",
            file_globs_include=["**/*.js", "**/*.ts", "**/*.jsx", "**/*.tsx"],
            content_indicators_any=["react", "from 'react'", "from \"react\"", "<", ">"],
            min_indicator_hits=1,
            matchers=[
                # React Components
                MatcherSpecV3(
                    id="react_component",
                    artifact_type="react_component",
                    patterns=[
                        RegexPatternV3(
                            regex=r"(?:export\s+(?:default\s+)?)?(?:function\s+(?P<component_name>\w+)|const\s+(?P<component_name_const>\w+)\s*=\s*(?:\([^)]*\)\s*=>|function))",
                            flags=["MULTILINE"],
                            captures={"component_name": "component_name", "component_name_const": "component_name_const"}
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
                        "component_name": FieldSpecV3(
                            source="capture",
                            value="component_name",
                            required=False
                        ),
                        "component_name_const": FieldSpecV3(
                            source="capture",
                            value="component_name_const",
                            required=False
                        )
                    },
                    signature=TemplateSpecV3(template="component:${component_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${component_name}"),
                    confidence=ConfidenceSpecV3(base=0.90)
                ),
                # React Hooks
                MatcherSpecV3(
                    id="react_hook",
                    artifact_type="react_hook",
                    patterns=[
                        RegexPatternV3(
                            regex=r"(?:export\s+)?(?:function\s+(?P<hook_name>use\w+)|const\s+(?P<hook_name_const>use\w+)\s*=\s*(?:\([^)]*\)\s*=>|function))",
                            flags=["MULTILINE"],
                            captures={"hook_name": "hook_name", "hook_name_const": "hook_name_const"}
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
                        "hook_name": FieldSpecV3(
                            source="capture",
                            value="hook_name",
                            required=False
                        ),
                        "hook_name_const": FieldSpecV3(
                            source="capture",
                            value="hook_name_const",
                            required=False
                        )
                    },
                    signature=TemplateSpecV3(template="hook:${hook_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${hook_name}"),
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

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains React code."""
        if not file_path.endswith((".js", ".ts", ".jsx", ".tsx")):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract React artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process to handle component name selection and filtering
        for artifact in raw_artifacts:
            if artifact.artifact_type == "react_component":
                # Get component name from either capture group
                component_name = artifact.metadata.get("component_name") or artifact.metadata.get("component_name_const")
                if not component_name or not component_name[0].isupper():
                    continue  # Skip if not PascalCase (React component convention)
                
                # Update metadata and signature
                artifact.metadata["component_name"] = component_name
                artifact.metadata["signature"] = f"component:{component_name}"
                if artifact.metadata.get("symbol_path"):
                    artifact.metadata["symbol_path"] = f"{file_path}::{component_name}" if file_path else None
            
            elif artifact.artifact_type == "react_hook":
                # Get hook name from either capture group
                hook_name = artifact.metadata.get("hook_name") or artifact.metadata.get("hook_name_const")
                if not hook_name:
                    continue
                
                # Update metadata and signature
                artifact.metadata["hook_name"] = hook_name
                artifact.metadata["signature"] = f"hook:{hook_name}"
                if artifact.metadata.get("symbol_path"):
                    artifact.metadata["symbol_path"] = f"{file_path}::{hook_name}" if file_path else None
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

