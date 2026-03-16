import re
from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3

class VueV3Extractor(CSTArtifactExtractor):
    def __init__(self):
        self.spec = ExtractorSpecV3(
            name="vue_v3",
            framework="vue",
            language="vue",
            version="3.0.0",
            description="Vue extractor (Spec v3)",
            file_globs_include=["**/*.vue"],
            content_indicators_all=["<script"],
            matchers=[
                MatcherSpecV3(
                    id="composable",
                    artifact_type="composable",
                    patterns=[
                        RegexPatternV3(
                            regex=r"function\s+(?P<name>use\w+)\s*\(",
                            captures={"name": "name"}
                        ),
                        RegexPatternV3(
                            regex=r"const\s+(?P<name>use\w+)\s*=\s*\(",
                            captures={"name": "name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="javascript",
                        steps=[
                            AnchorStepV3(op="brace_expand_balanced_block")
                        ]
                    ),
                    fields={
                        "composable_name": FieldSpecV3(
                            source="capture",
                            value="name"
                        )
                    },
                    signature=TemplateSpecV3(template="composable:${composable_name}")
                ),
                MatcherSpecV3(
                    id="component",
                    artifact_type="component",
                    patterns=[
                        RegexPatternV3(regex=r"defineComponent\s*\(")
                    ],
                    anchor=AnchorSpecV3(
                        language="javascript",
                        steps=[
                            AnchorStepV3(op="paren_expand_balanced_block")
                        ]
                    ),
                    fields={},
                    signature=TemplateSpecV3(template="component:defineComponent")
                )
            ],
            preprocess={"type": "vue_script_block"},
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

