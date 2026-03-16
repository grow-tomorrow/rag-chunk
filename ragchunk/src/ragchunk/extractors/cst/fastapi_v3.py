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

class FastAPIV3Extractor(CSTArtifactExtractor):
    def __init__(self):
        self.spec = ExtractorSpecV3(
            name="fastapi_v3",
            framework="fastapi",
            language="python",
            version="3.0.0",
            description="FastAPI extractor (Spec v3)",
            file_globs_include=["**/*.py"],
            # Tightened import check to avoid false positives on 'fastapi' variable names
            imports_any=["from fastapi", "import fastapi", "APIRouter"],
            matchers=[
                MatcherSpecV3(
                    id="route",
                    artifact_type="route",
                    patterns=[
                        RegexPatternV3(
                            # Matches @app.get("/path") or @router.post('/path')
                            # Capture method and path string
                            regex=r"@(app|router)\.(?P<method>get|post|put|delete|patch|options|head|trace)\s*\(\s*[\"'](?P<path>[^\"']+)[\"']",
                            flags=["MULTILINE"],
                            captures={"method": "method", "path": "path"}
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
                        "method": FieldSpecV3(
                            source="capture",
                            value="method",
                            transforms=[TransformV3(name="upper")]
                        ),
                        "path": FieldSpecV3(
                            source="capture",
                            value="path",
                            transforms=[TransformV3(name="strip")]
                        ),
                        "has_dependency": FieldSpecV3(
                            source="derive",
                            value={
                                "function": "content_contains",
                                "args": {"substr": "Depends", "scope": "span"}
                            }
                        )
                    },
                    signature=TemplateSpecV3(
                        template="${method}:${path}"
                    ),
                    symbol_path=TemplateSpecV3(
                        template="${file_path}::route.${path}",
                        transforms={
                            "path": [TransformV3(name="path_norm"), TransformV3(name="slugify")]
                        }
                    ),
                    confidence=ConfidenceSpecV3(
                        base=0.90,
                        rules=[
                            ConfidenceRuleV3(
                                when=ConditionV3(content_contains="Depends"),
                                delta=0.05
                            ),
                            ConfidenceRuleV3(
                                when=ConditionV3(
                                    any_of=[
                                        ConditionV3(content_contains="APIRouter"),
                                        ConditionV3(content_contains="FastAPI(")
                                    ]
                                ),
                                delta=0.05
                            )
                        ]
                    )
                )
            ],
            dedupe=DedupePolicyV3(
                key_fields=["artifact_type", "signature"],
                keep="highest_confidence"
            ),
            overlap=OverlapPolicyV3(
                mode="keep_best_by_priority_then_confidence"
            )
        )
        self.runner = SpecRunnerV3(self.spec)

    def supports_file(self, file_path: str, content: str) -> bool:
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        yield from self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata)

    def get_artifact_types(self) -> List[str]:
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        return self.spec.version

