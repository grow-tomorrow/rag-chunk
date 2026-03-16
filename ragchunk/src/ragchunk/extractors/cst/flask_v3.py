"""Flask v3: Spec-driven CST extractor."""

import re
from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3, TransformV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class FlaskV3Extractor(CSTArtifactExtractor):
    """Flask v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - flask_route
    - flask_blueprint
    """

    def __init__(self):
        """Initialize Flask v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="flask_v3",
            framework="flask",
            language="python",
            version="3.0.0",
            description="Flask extractor (Spec v3)",
            file_globs_include=["**/*.py"],
            content_indicators_any=["flask", "Blueprint", "@app.route", "@bp.route", "@blueprint.route"],
            min_indicator_hits=1,
            matchers=[
                # Flask Routes
                MatcherSpecV3(
                    id="flask_route",
                    artifact_type="flask_route",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@(?:app|bp|blueprint)\.route\s*\(\s*['\"](?P<path>[^'\"]+)['\"]\s*(?:,\s*methods\s*=\s*\[(?P<methods_str>[^\]]+)\])?",
                            flags=["MULTILINE"],
                            captures={"path": "path", "methods_str": "methods_str"}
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
                        "path": FieldSpecV3(
                            source="capture",
                            value="path"
                        ),
                        "methods_str": FieldSpecV3(
                            source="capture",
                            value="methods_str",
                            required=False
                        )
                    },
                    signature=TemplateSpecV3(template="GET:${path}"),  # Default, will be updated in post-processing
                    symbol_path=TemplateSpecV3(template="${file_path}::route.${path}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Flask Blueprints
                MatcherSpecV3(
                    id="flask_blueprint",
                    artifact_type="flask_blueprint",
                    patterns=[
                        RegexPatternV3(
                            regex=r"(?:^|\n)\s*(?P<blueprint_name>\w+)\s*=\s*Blueprint\s*\(",
                            flags=["MULTILINE"],
                            captures={"blueprint_name": "blueprint_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="python",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="paren_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "blueprint_name": FieldSpecV3(
                            source="capture",
                            value="blueprint_name"
                        )
                    },
                    signature=TemplateSpecV3(template="blueprint:${blueprint_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${blueprint_name}"),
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
        """Check if file contains Flask code."""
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
        """Extract Flask artifacts."""
        # Pre-process to handle methods parsing
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process to parse methods and update signatures
        for artifact in raw_artifacts:
            if artifact.artifact_type == "flask_route":
                # Parse methods from methods_str if available
                methods_str = artifact.metadata.get("methods_str")
                if methods_str:
                    methods = [m.strip().strip("'\"") for m in methods_str.split(",")]
                else:
                    methods = ["GET"]
                
                # Update metadata
                artifact.metadata["methods"] = methods
                
                # Update signature with sorted methods
                sorted_methods = sorted(methods)
                path = artifact.metadata.get("path", "")
                artifact.metadata["signature"] = f"{','.join(sorted_methods)}:{path}"
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

