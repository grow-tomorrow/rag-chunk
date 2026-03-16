"""WordPress v3: Spec-driven CST extractor."""

from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, ConfidenceSpecV3, ConfidenceRuleV3,
    ConditionV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3, TransformV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3


class WordPressV3Extractor(CSTArtifactExtractor):
    """WordPress v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - wp_action
    - wp_filter
    - wp_shortcode
    - wp_rest_route
    """

    def __init__(self):
        """Initialize WordPress v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="wordpress_v3",
            framework="wordpress",
            language="php",
            version="3.0.0",
            description="WordPress extractor (Spec v3)",
            file_globs_include=["**/*.php"],
            content_indicators_any=["add_action", "add_filter", "add_shortcode", "register_rest_route", "WP_"],
            min_indicator_hits=1,
            matchers=[
                # WordPress Actions
                MatcherSpecV3(
                    id="wp_action",
                    artifact_type="wp_action",
                    patterns=[
                        RegexPatternV3(
                            regex=r"add_action\s*\(\s*['\"](?P<hook_name>[^'\"]+)['\"]\s*,\s*['\"]?(?P<handler>[^'\")]+)['\"]?",
                            flags=["MULTILINE"],
                            captures={"hook_name": "hook_name", "handler": "handler"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="php",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="paren_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "hook_name": FieldSpecV3(
                            source="capture",
                            value="hook_name"
                        ),
                        "handler": FieldSpecV3(
                            source="capture",
                            value="handler",
                            transforms=[TransformV3(name="strip")]
                        )
                    },
                    signature=TemplateSpecV3(template="action:${hook_name}:${handler}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::action.${hook_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # WordPress Filters
                MatcherSpecV3(
                    id="wp_filter",
                    artifact_type="wp_filter",
                    patterns=[
                        RegexPatternV3(
                            regex=r"add_filter\s*\(\s*['\"](?P<filter_name>[^'\"]+)['\"]\s*,\s*['\"]?(?P<handler>[^'\")]+)['\"]?",
                            flags=["MULTILINE"],
                            captures={"filter_name": "filter_name", "handler": "handler"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="php",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="paren_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "filter_name": FieldSpecV3(
                            source="capture",
                            value="filter_name"
                        ),
                        "handler": FieldSpecV3(
                            source="capture",
                            value="handler",
                            transforms=[TransformV3(name="strip")]
                        )
                    },
                    signature=TemplateSpecV3(template="filter:${filter_name}:${handler}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::filter.${filter_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # WordPress Shortcodes
                MatcherSpecV3(
                    id="wp_shortcode",
                    artifact_type="wp_shortcode",
                    patterns=[
                        RegexPatternV3(
                            regex=r"add_shortcode\s*\(\s*['\"](?P<shortcode_name>[^'\"]+)['\"]\s*,\s*['\"]?(?P<handler>[^'\")]+)['\"]?",
                            flags=["MULTILINE"],
                            captures={"shortcode_name": "shortcode_name", "handler": "handler"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="php",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="paren_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "shortcode_name": FieldSpecV3(
                            source="capture",
                            value="shortcode_name"
                        ),
                        "handler": FieldSpecV3(
                            source="capture",
                            value="handler",
                            transforms=[TransformV3(name="strip")]
                        )
                    },
                    signature=TemplateSpecV3(template="shortcode:${shortcode_name}:${handler}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::shortcode.${shortcode_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # WordPress REST Routes
                MatcherSpecV3(
                    id="wp_rest_route",
                    artifact_type="wp_rest_route",
                    patterns=[
                        RegexPatternV3(
                            regex=r"register_rest_route\s*\(\s*['\"](?P<namespace>[^'\"]+)['\"]\s*,\s*['\"](?P<route>[^'\"]+)['\"]",
                            flags=["MULTILINE"],
                            captures={"namespace": "namespace", "route": "route"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="php",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="paren_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "namespace": FieldSpecV3(
                            source="capture",
                            value="namespace"
                        ),
                        "route": FieldSpecV3(
                            source="capture",
                            value="route"
                        )
                    },
                    signature=TemplateSpecV3(template="rest_route:${namespace}:${route}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::rest.${namespace}.${route}"),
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
        """Check if file contains WordPress code."""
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
        """Extract WordPress artifacts."""
        yield from self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata)

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

