"""SQL DDL statements extractor (tables, views, indexes, constraints)."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class SQLDDLExtractor(ASTArtifactExtractor):
    """Extract SQL DDL statements: tables, views, indexes, constraints."""

    def __init__(self):
        """Initialize SQL DDL extractor."""
        # Pattern for CREATE TABLE
        self.table_pattern = re.compile(
            r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)",
            re.IGNORECASE | re.MULTILINE,
        )
        # Pattern for CREATE VIEW
        self.view_pattern = re.compile(
            r"CREATE\s+(?:OR\s+REPLACE\s+)?VIEW\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)",
            re.IGNORECASE | re.MULTILINE,
        )
        # Pattern for CREATE INDEX
        self.index_pattern = re.compile(
            r"CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)",
            re.IGNORECASE | re.MULTILINE,
        )
        # Pattern for ALTER TABLE ... ADD CONSTRAINT
        self.constraint_pattern = re.compile(
            r"ALTER\s+TABLE\s+(\w+)\s+ADD\s+CONSTRAINT\s+(\w+)",
            re.IGNORECASE | re.MULTILINE,
        )

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: dict,
    ) -> Iterator[Artifact]:
        """
        Extract SQL DDL artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for tables, views, indexes, and constraints
        """
        # Extract tables
        for match in self.table_pattern.finditer(content):
            table_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_statement_end(content, start_pos)

            table_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"table:{table_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="sql_table",
                content=table_content,
                metadata={
                    **parser_metadata,
                    "table_name": table_name,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_byte": start_pos,
                    "end_byte": end_pos,
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

        # Extract views
        for match in self.view_pattern.finditer(content):
            view_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_statement_end(content, start_pos)

            view_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"view:{view_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="sql_view",
                content=view_content,
                metadata={
                    **parser_metadata,
                    "view_name": view_name,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_byte": start_pos,
                    "end_byte": end_pos,
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

        # Extract indexes
        for match in self.index_pattern.finditer(content):
            index_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_statement_end(content, start_pos)

            index_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"index:{index_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="sql_index",
                content=index_content,
                metadata={
                    **parser_metadata,
                    "index_name": index_name,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_byte": start_pos,
                    "end_byte": end_pos,
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

        # Extract constraints
        for match in self.constraint_pattern.finditer(content):
            table_name = match.group(1)
            constraint_name = match.group(2)
            start_pos = match.start()
            end_pos = self._find_statement_end(content, start_pos)

            constraint_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"constraint:{table_name}:{constraint_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="sql_constraint",
                content=constraint_content,
                metadata={
                    **parser_metadata,
                    "table_name": table_name,
                    "constraint_name": constraint_name,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_byte": start_pos,
                    "end_byte": end_pos,
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

    def _find_statement_end(self, content: str, start_pos: int) -> int:
        """Find end of SQL statement (semicolon or end of file)."""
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

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["sql_table", "sql_view", "sql_index", "sql_constraint"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains SQL DDL statements."""
        if not file_path.endswith(".sql"):
            return False

        return (
            "CREATE TABLE" in content.upper()
            or "CREATE VIEW" in content.upper()
            or "CREATE INDEX" in content.upper()
            or "ALTER TABLE" in content.upper()
        )

