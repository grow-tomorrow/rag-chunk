"""Pydantic model and validator extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class PydanticExtractor(ASTArtifactExtractor):
    """Extract Pydantic models and validators."""

    def __init__(self):
        """Initialize Pydantic extractor."""
        # Pattern for BaseModel classes
        self.model_pattern = re.compile(
            r"class\s+(\w+)\s*\([^)]*BaseModel",
            re.MULTILINE,
        )
        # Pattern for validators
        self.validator_pattern = re.compile(
            r"@validator\s*\(\s*['\"]([^'\"]+)['\"]\s*\)",
            re.MULTILINE,
        )

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: dict,
    ) -> Iterator[Artifact]:
        """
        Extract Pydantic models and validators from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for models and validators
        """
        # Extract models
        for match in self.model_pattern.finditer(content):
            model_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_class_end(content, start_pos)

            model_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"model:{model_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="pydantic_model",
                content=model_content,
                metadata={
                    **parser_metadata,
                    "model_name": model_name,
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

        # Extract validators
        for match in self.validator_pattern.finditer(content):
            field_name = match.group(1)
            start_pos = match.start()

            # Find validator function
            func_match = self._find_function_after_decorator(content, start_pos)
            if not func_match:
                continue

            func_start = func_match.start()
            func_end = self._find_function_end(content, func_start)

            validator_content = content[func_start:func_end]
            start_line = content[:func_start].count("\n") + 1
            end_line = content[:func_end].count("\n") + 1

            signature = f"validator:{field_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="pydantic_validator",
                content=validator_content,
                metadata={
                    **parser_metadata,
                    "field_name": field_name,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_byte": func_start,
                    "end_byte": func_end,
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

    def _find_function_after_decorator(self, content: str, decorator_pos: int) -> re.Match | None:
        """Find function definition after decorator."""
        remaining = content[decorator_pos:]
        func_match = re.search(r"^\s*def\s+(\w+)\s*\(", remaining, re.MULTILINE)
        return func_match

    def _find_class_end(self, content: str, start_pos: int) -> int:
        """Find end of class definition."""
        pos = start_pos
        in_string = False
        string_char = None

        # Find class definition line
        while pos < len(content) and content[pos] != "\n":
            pos += 1

        # Get base indent
        line_start = pos
        while line_start > 0 and content[line_start - 1] != "\n":
            line_start -= 1
        base_indent = len(content[line_start:pos]) - len(content[line_start:pos].lstrip())

        pos += 1  # Move past newline

        while pos < len(content):
            char = content[pos]

            if char in ('"', "'", "`") and (pos == 0 or content[pos - 1] != "\\"):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None

            if not in_string and char == "\n":
                # Check if next line is at same or less indent (end of class)
                next_line_start = pos + 1
                if next_line_start >= len(content):
                    return len(content)

                next_line_end = next_line_start
                while next_line_end < len(content) and content[next_line_end] != "\n":
                    next_line_end += 1

                next_line = content[next_line_start:next_line_end]
                next_indent = len(next_line) - len(next_line.lstrip())

                if next_line.strip() and next_indent <= base_indent:
                    return pos + 1

            pos += 1

        return len(content)

    def _find_function_end(self, content: str, start_pos: int) -> int:
        """Find end of function definition."""
        pos = start_pos
        in_string = False
        string_char = None

        # Find function definition line
        while pos < len(content) and content[pos] != "\n":
            pos += 1

        # Get base indent
        line_start = pos
        while line_start > 0 and content[line_start - 1] != "\n":
            line_start -= 1
        base_indent = len(content[line_start:pos]) - len(content[line_start:pos].lstrip())

        pos += 1  # Move past newline

        while pos < len(content):
            char = content[pos]

            if char in ('"', "'", "`") and (pos == 0 or content[pos - 1] != "\\"):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None

            if not in_string and char == "\n":
                # Check if next line is at same or less indent (end of function)
                next_line_start = pos + 1
                if next_line_start >= len(content):
                    return len(content)

                next_line_end = next_line_start
                while next_line_end < len(content) and content[next_line_end] != "\n":
                    next_line_end += 1

                next_line = content[next_line_start:next_line_end]
                next_indent = len(next_line) - len(next_line.lstrip())

                if next_line.strip() and next_indent <= base_indent:
                    return pos + 1

            pos += 1

        return len(content)

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["pydantic_model", "pydantic_validator"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Pydantic code."""
        if not file_path.endswith(".py"):
            return False

        return "pydantic" in content.lower() or "BaseModel" in content

