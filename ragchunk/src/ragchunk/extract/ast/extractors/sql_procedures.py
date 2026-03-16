"""SQL stored procedures, functions, and triggers extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class SQLProceduresExtractor(ASTArtifactExtractor):
    """Extract SQL stored procedures, functions, and triggers."""

    def __init__(self):
        """Initialize SQL procedures extractor."""
        # Pattern for CREATE PROCEDURE
        self.procedure_pattern = re.compile(
            r"CREATE\s+(?:OR\s+REPLACE\s+)?PROCEDURE\s+(\w+)\s*\(",
            re.IGNORECASE | re.MULTILINE,
        )
        # Pattern for CREATE FUNCTION
        self.function_pattern = re.compile(
            r"CREATE\s+(?:OR\s+REPLACE\s+)?FUNCTION\s+(\w+)\s*\(",
            re.IGNORECASE | re.MULTILINE,
        )
        # Pattern for CREATE TRIGGER
        self.trigger_pattern = re.compile(
            r"CREATE\s+(?:OR\s+REPLACE\s+)?TRIGGER\s+(\w+)",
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
        Extract SQL procedure artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for procedures, functions, and triggers
        """
        # Extract procedures
        for match in self.procedure_pattern.finditer(content):
            proc_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_procedure_end(content, start_pos)

            proc_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"procedure:{proc_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="sql_procedure",
                content=proc_content,
                metadata={
                    **parser_metadata,
                    "procedure_name": proc_name,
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

        # Extract functions
        for match in self.function_pattern.finditer(content):
            func_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_procedure_end(content, start_pos)

            func_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"function:{func_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="sql_function",
                content=func_content,
                metadata={
                    **parser_metadata,
                    "function_name": func_name,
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

        # Extract triggers
        for match in self.trigger_pattern.finditer(content):
            trigger_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_procedure_end(content, start_pos)

            trigger_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"trigger:{trigger_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="sql_trigger",
                content=trigger_content,
                metadata={
                    **parser_metadata,
                    "trigger_name": trigger_name,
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

    def _find_procedure_end(self, content: str, start_pos: int) -> int:
        """Find end of procedure/function/trigger (END; or semicolon)."""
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
                # Check for BEGIN
                if content[pos:pos+5].upper() == "BEGIN":
                    begin_count += 1
                    found_begin = True
                    pos += 4
                # Check for END
                elif content[pos:pos+3].upper() == "END":
                    begin_count -= 1
                    if found_begin and begin_count == 0:
                        # Look for semicolon after END
                        pos += 3
                        while pos < len(content) and content[pos] in " \t\n":
                            pos += 1
                        if pos < len(content) and content[pos] == ";":
                            return pos + 1
                        return pos
                elif char == ";":
                    if not found_begin:
                        return pos + 1

            pos += 1

        return len(content)

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["sql_procedure", "sql_function", "sql_trigger"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains SQL procedures."""
        if not file_path.endswith(".sql"):
            return False

        return (
            "CREATE PROCEDURE" in content.upper()
            or "CREATE FUNCTION" in content.upper()
            or "CREATE TRIGGER" in content.upper()
        )

