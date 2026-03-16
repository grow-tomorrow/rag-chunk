import re
from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, AnchorSpecV3, AnchorStepV3,
    FieldSpecV3, TemplateSpecV3, SpecDefaultsV3, DedupePolicyV3, OverlapPolicyV3
)
from ragchunk.extractors.cst.spec_runner_v3 import SpecRunnerV3

class NestJSV3Extractor(CSTArtifactExtractor):
    def __init__(self):
        self.spec = ExtractorSpecV3(
            name="nestjs_v3",
            framework="nestjs",
            language="typescript",
            version="3.0.0",
            description="NestJS extractor (Spec v3)",
            file_globs_include=["**/*.ts"],
            imports_any=["@nestjs/common", "@nestjs/core"],
            matchers=[
                MatcherSpecV3(
                    id="controller",
                    artifact_type="controller",
                    patterns=[
                        RegexPatternV3(regex=r"@Controller\s*(?:\([^)]*\))?")
                    ],
                    anchor=AnchorSpecV3(
                        language="typescript",
                        steps=[
                            AnchorStepV3(op="ts_expand_to_exported_class_after_decorator")
                        ]
                    ),
                    fields={
                        "controller_name": FieldSpecV3(
                            source="derive",
                            value="exported_class_name"
                        )
                    },
                    signature=TemplateSpecV3(template="controller:${controller_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${controller_name}")
                ),
                MatcherSpecV3(
                    id="injectable",
                    artifact_type="injectable",
                    patterns=[
                         RegexPatternV3(regex=r"@Injectable\s*(?:\([^)]*\))?")
                    ],
                    anchor=AnchorSpecV3(
                        language="typescript",
                         steps=[
                            AnchorStepV3(op="ts_expand_to_exported_class_after_decorator")
                        ]
                    ),
                     fields={
                        "injectable_name": FieldSpecV3(
                            source="derive",
                            value="exported_class_name"
                        )
                    },
                    signature=TemplateSpecV3(template="injectable:${injectable_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${injectable_name}")
                ),
                 MatcherSpecV3(
                    id="module",
                    artifact_type="module",
                    patterns=[
                         RegexPatternV3(regex=r"@Module\s*(?:\([^)]*\))?")
                    ],
                    anchor=AnchorSpecV3(
                        language="typescript",
                         steps=[
                            AnchorStepV3(op="ts_expand_to_exported_class_after_decorator")
                        ]
                    ),
                     fields={
                        "module_name": FieldSpecV3(
                            source="derive",
                            value="exported_class_name"
                        )
                    },
                    signature=TemplateSpecV3(template="module:${module_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::${module_name}")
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

