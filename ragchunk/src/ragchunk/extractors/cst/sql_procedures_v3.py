"""SQL Procedures v3: Spec-driven CST extractor."""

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


class SQLProceduresV3Extractor(CSTArtifactExtractor):
    """SQL Procedures v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - sql_procedure
    - sql_function
    - sql_trigger
    """

    def __init__(self):
        """Initialize SQL Procedures v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="sql_procedures_v3",
            framework="sql",
            language="sql",
            version="3.0.0",
            description="SQL Procedures extractor (Spec v3)",
            file_globs_include=["**/*.sql"],
            content_indicators_any=["CREATE PROCEDURE", "CREATE FUNCTION", "CREATE TRIGGER"],
            min_indicator_hits=1,
            matchers=[
                # SQL Procedures
                MatcherSpecV3(
                    id="sql_procedure",
                    artifact_type="sql_procedure",
                    patterns=[
                        RegexPatternV3(
                            regex=r"CREATE\s+(?:OR\s+REPLACE\s+)?PROCEDURE\s+(?P<procedure_name>\w+)\s*\(",
                            flags=["IGNORECASE", "MULTILINE"],
                            captures={"procedure_name": "procedure_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="sql",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={
                        "procedure_name": FieldSpecV3(
                            source="capture",
                            value="procedure_name"
                        )
                    },
                    signature=TemplateSpecV3(template="procedure:${procedure_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::procedure.${procedure_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # SQL Functions
                MatcherSpecV3(
                    id="sql_function",
                    artifact_type="sql_function",
                    patterns=[
                        RegexPatternV3(
                            regex=r"CREATE\s+(?:OR\s+REPLACE\s+)?FUNCTION\s+(?P<function_name>\w+)\s*\(",
                            flags=["IGNORECASE", "MULTILINE"],
                            captures={"function_name": "function_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="sql",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={
                        "function_name": FieldSpecV3(
                            source="capture",
                            value="function_name"
                        )
                    },
                    signature=TemplateSpecV3(template="function:${function_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::function.${function_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # SQL Triggers
                MatcherSpecV3(
                    id="sql_trigger",
                    artifact_type="sql_trigger",
                    patterns=[
                        RegexPatternV3(
                            regex=r"CREATE\s+(?:OR\s+REPLACE\s+)?TRIGGER\s+(?P<trigger_name>\w+)",
                            flags=["IGNORECASE", "MULTILINE"],
                            captures={"trigger_name": "trigger_name"}
                        )
                    ],
                    anchor=AnchorSpecV3(
                        language="sql",
                        steps=[
                            AnchorStepV3(op="rebase_to_match_start"),
                            AnchorStepV3(op="expand_to_line_end")
                        ]
                    ),
                    fields={
                        "trigger_name": FieldSpecV3(
                            source="capture",
                            value="trigger_name"
                        )
                    },
                    signature=TemplateSpecV3(template="trigger:${trigger_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::trigger.${trigger_name}"),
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
        """Check if file contains SQL procedures."""
        if not file_path.endswith(".sql"):
            return False
        return self.runner.supports_file(file_path, content)

    def _find_procedure_end(self, content: str, start_pos: int) -> int:
        """Find end of SQL procedure/function/trigger."""
        pos = start_pos
        in_string = False
        string_char = None
        found_begin = False
        begin_count = 0
        while pos < len(content):
            char = content[pos]
            if char in ('"', "'") and (pos == 0 or content[pos - 1] != "\\"):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None
            if not in_string:
                if pos + 5 <= len(content) and content[pos:pos+5].upper() == "BEGIN":
                    begin_count += 1
                    found_begin = True
                    pos += 4
                elif pos + 3 <= len(content) and content[pos:pos+3].upper() == "END":
                    begin_count -= 1
                    if found_begin and begin_count == 0:
                        pos += 3
                        while pos < len(content) and content[pos] in " \t\n":
                            pos += 1
                        if pos < len(content) and content[pos] == ";":
                            return pos + 1
                        return pos
                elif char == ";" and not found_begin:
                    return pos + 1
            pos += 1
        return len(content)

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract SQL procedure artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process to find procedure/function/trigger ends
        for artifact in raw_artifacts:
            start_pos = artifact.metadata.get("start_byte", 0)
            end_pos = self._find_procedure_end(content, start_pos)
            
            # Update artifact to include full procedure/function/trigger
            artifact.metadata["start_byte"] = start_pos
            artifact.metadata["end_byte"] = end_pos
            artifact.metadata["start_line"] = content[:start_pos].count("\n") + 1
            artifact.metadata["end_line"] = content[:end_pos].count("\n") + 1
            artifact.content = content[start_pos:end_pos]
            
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return list({m.artifact_type for m in self.spec.matchers})

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return self.spec.version

