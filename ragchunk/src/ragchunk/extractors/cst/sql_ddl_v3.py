"""SQL DDL v3: Spec-driven CST extractor."""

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


class SQLDDLV3Extractor(CSTArtifactExtractor):
    """SQL DDL v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - sql_table
    - sql_view
    - sql_index
    - sql_constraint
    """

    def __init__(self):
        """Initialize SQL DDL v3 extractor."""
        self.spec = ExtractorSpecV3(
            name="sql_ddl_v3",
            framework="sql",
            language="sql",
            version="3.0.0",
            description="SQL DDL extractor (Spec v3)",
            file_globs_include=["**/*.sql"],
            content_indicators_any=["CREATE TABLE", "CREATE VIEW", "CREATE INDEX", "ALTER TABLE"],
            min_indicator_hits=1,
            matchers=[
                # SQL Tables
                MatcherSpecV3(
                    id="sql_table",
                    artifact_type="sql_table",
                    patterns=[
                        RegexPatternV3(
                            regex=r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?P<table_name>\w+)",
                            flags=["IGNORECASE", "MULTILINE"],
                            captures={"table_name": "table_name"}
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
                        "table_name": FieldSpecV3(
                            source="capture",
                            value="table_name"
                        )
                    },
                    signature=TemplateSpecV3(template="table:${table_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::table.${table_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # SQL Views
                MatcherSpecV3(
                    id="sql_view",
                    artifact_type="sql_view",
                    patterns=[
                        RegexPatternV3(
                            regex=r"CREATE\s+(?:OR\s+REPLACE\s+)?VIEW\s+(?:IF\s+NOT\s+EXISTS\s+)?(?P<view_name>\w+)",
                            flags=["IGNORECASE", "MULTILINE"],
                            captures={"view_name": "view_name"}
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
                        "view_name": FieldSpecV3(
                            source="capture",
                            value="view_name"
                        )
                    },
                    signature=TemplateSpecV3(template="view:${view_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::view.${view_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # SQL Indexes
                MatcherSpecV3(
                    id="sql_index",
                    artifact_type="sql_index",
                    patterns=[
                        RegexPatternV3(
                            regex=r"CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?(?P<index_name>\w+)",
                            flags=["IGNORECASE", "MULTILINE"],
                            captures={"index_name": "index_name"}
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
                        "index_name": FieldSpecV3(
                            source="capture",
                            value="index_name"
                        )
                    },
                    signature=TemplateSpecV3(template="index:${index_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::index.${index_name}"),
                    confidence=ConfidenceSpecV3(base=0.95)
                ),
                # SQL Constraints
                MatcherSpecV3(
                    id="sql_constraint",
                    artifact_type="sql_constraint",
                    patterns=[
                        RegexPatternV3(
                            regex=r"ALTER\s+TABLE\s+(?P<table_name>\w+)\s+ADD\s+CONSTRAINT\s+(?P<constraint_name>\w+)",
                            flags=["IGNORECASE", "MULTILINE"],
                            captures={"table_name": "table_name", "constraint_name": "constraint_name"}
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
                        "table_name": FieldSpecV3(
                            source="capture",
                            value="table_name"
                        ),
                        "constraint_name": FieldSpecV3(
                            source="capture",
                            value="constraint_name"
                        )
                    },
                    signature=TemplateSpecV3(template="constraint:${table_name}:${constraint_name}"),
                    symbol_path=TemplateSpecV3(template="${file_path}::constraint.${table_name}.${constraint_name}"),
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
        """Check if file contains SQL DDL."""
        if not file_path.endswith(".sql"):
            return False
        return self.runner.supports_file(file_path, content)

    def _find_statement_end(self, content: str, start_pos: int) -> int:
        """Find end of SQL statement (semicolon)."""
        pos = start_pos
        in_string = False
        string_char = None
        while pos < len(content):
            char = content[pos]
            if char in ('"', "'") and (pos == 0 or content[pos - 1] != "\\"):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None
            if not in_string and char == ";":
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
        """Extract SQL DDL artifacts."""
        raw_artifacts = list(self.runner.extract_artifacts(source_ref, file_path, content, parser_metadata))
        
        # Post-process to find statement ends (semicolons)
        for artifact in raw_artifacts:
            start_pos = artifact.metadata.get("start_byte", 0)
            end_pos = self._find_statement_end(content, start_pos)
            
            # Update artifact to include full statement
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

