"""Django v3: Spec-driven CST extractor."""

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


class DjangoV3Extractor(CSTArtifactExtractor):
    """Django v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - django.route_list
    - django.route
    - django.model
    - django.view_function
    - django.view_class
    - django.admin
    """

    def __init__(self):
        """Initialize Django v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="django_v3",
            framework="django",
            language="python",
            version="3.0.0",
            description="Django extractor (Spec v3)",
            file_globs_include=["**/*.py"],
            path_substrings_any=["models.py", "views.py", "urls.py", "admin.py", "serializers.py"],
            content_indicators_any=["from django", "import django", "models.Model", "urlpatterns =", "django.urls"],
            min_indicator_hits=1,
            matchers=[
                # Django Models
                MatcherSpecV3(
                    id="django_model",
                    artifact_type="django.model",
                    patterns=[
                        RegexPatternV3(
                            regex=r"class\s+(?P<model_name>\w+)\s*\([^)]*models\.Model",
                            flags=["MULTILINE"],
                            captures={"model_name": "model_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="python",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="python_expand_block_by_indent")
                        ]
                    ),
                    fields={
                        "model_name": FieldSpecV3(
                            source="capture",
                            value="model_name"
                        )
                    },
                    signature=TemplateSpecV3(template="django.model:${model_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${model_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Django View Functions
                MatcherSpecV3(
                    id="django_view_function",
                    artifact_type="django.view_function",
                    patterns=[
                        RegexPatternV3(
                            regex=r"def\s+(?P<view_name>\w+)\s*\(\s*request",
                            flags=["MULTILINE"],
                            captures={"view_name": "view_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="python",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="python_expand_block_by_indent")
                        ]
                    ),
                    fields={
                        "view_name": FieldSpecV3(
                            source="capture",
                            value="view_name"
                        )
                    },
                    signature=TemplateSpecV3(template="django.view_function:${view_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${view_name}"),
                    confidence=ConfidenceSpecV3(base=0.85)
                ),
                # Django View Classes
                MatcherSpecV3(
                    id="django_view_class",
                    artifact_type="django.view_class",
                    patterns=[
                        RegexPatternV3(
                            regex=r"class\s+(?P<view_name>\w+View)\s*(?:\([^)]+\))?\s*:",
                            flags=["MULTILINE"],
                            captures={"view_name": "view_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="python",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="python_expand_block_by_indent")
                        ]
                    ),
                    fields={
                        "view_name": FieldSpecV3(
                            source="capture",
                            value="view_name"
                        )
                    },
                    signature=TemplateSpecV3(template="django.view_class:${view_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${view_name}"),
                    confidence=ConfidenceSpecV3(base=0.90)
                ),
                # Django Admin - @admin.register decorator
                MatcherSpecV3(
                    id="django_admin_register",
                    artifact_type="django.admin",
                    patterns=[
                        RegexPatternV3(
                            regex=r"@admin\.register\s*\((?P<model_name>[^)]+)\)",
                            flags=["MULTILINE"],
                            captures={"model_name": "model_name"}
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
                        "model_name": FieldSpecV3(
                            source="capture",
                            value="model_name",
                            transforms=[TransformV3(name="strip")]
                        )
                    },
                    signature=TemplateSpecV3(template="django.admin:${model_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::admin.${model_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # Django Admin - admin.site.register calls
                MatcherSpecV3(
                    id="django_admin_site_register",
                    artifact_type="django.admin",
                    patterns=[
                        RegexPatternV3(
                            regex=r"admin\.site\.register\s*\(\s*(?P<model_name>[^,)]+)",
                            flags=["MULTILINE"],
                            captures={"model_name": "model_name"}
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
                        "model_name": FieldSpecV3(
                            source="capture",
                            value="model_name",
                            transforms=[TransformV3(name="strip")]
                        )
                    },
                    signature=TemplateSpecV3(template="django.admin:${model_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::admin.${model_name}"),
                    confidence=ConfidenceSpecV3(base=0.90)
                ),
                # Django Route List (urlpatterns)
                MatcherSpecV3(
                    id="django_route_list",
                    artifact_type="django.route_list",
                    patterns=[
                        RegexPatternV3(
                            regex=r"urlpatterns\s*=\s*\[",
                            flags=["MULTILINE"]
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="python",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="bracket_expand_balanced_block")
                        ]
                    ),
                    fields={},
                    signature=TemplateSpecV3(template="django.route_list:urlpatterns"),
                    symbol_path=TemplateSpecV3(template="${file_path}::urlpatterns"),
                    confidence=ConfidenceSpecV3(base=0.90),
                    priority=0  # Lower priority than individual routes
                ),
                # Django Routes (path calls)
                MatcherSpecV3(
                    id="django_route",
                    artifact_type="django.route",
                    patterns=[
                        RegexPatternV3(
                            regex=r"path\s*\(\s*['\"](?P<url_path>[^'\"]+)['\"]\s*,\s*(?P<view>[^,)]+)\s*(?:,\s*name\s*=\s*['\"](?P<name>[^'\"]+)['\"])?",
                            flags=["MULTILINE"],
                            captures={"url_path": "url_path", "view": "view", "name": "name"}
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
                        "url_path": FieldSpecV3(
                            source="capture",
                            value="url_path"
                        ),
                        "view": FieldSpecV3(
                            source="capture",
                            value="view",
                            transforms=[TransformV3(name="strip")]
                        ),
                        "name": FieldSpecV3(
                            source="capture",
                            value="name",
                            required=False
                        )
                    },
                    signature=TemplateSpecV3(template="django.route:${url_path}:${view}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::route.${url_path}"),
                    confidence=ConfidenceSpecV3(
                        base=0.70,
                        rules=[
                            ConfidenceRuleV3(
                                when=ConditionV3(content_contains="django.urls"),
                                delta=0.20
                            )
                        ],
                        clamp=(0.0, 1.0)
                    )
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
                default_confidence=0.85,
                default_priority=1
            )
        )
        self.runner = SpecRunnerV3(self.spec)

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Django code."""
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract Django artifacts."""
        yield from self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata)

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

