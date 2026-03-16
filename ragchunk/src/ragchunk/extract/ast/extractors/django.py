"""Django views, URLs, and models extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class DjangoExtractor(ASTArtifactExtractor):
    """Extract Django views, URLs, and models."""

    def __init__(self):
        """Initialize Django extractor."""
        # Pattern for path() calls
        self.path_pattern = re.compile(
            r"path\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*([^,)]+)\s*(?:,\s*name\s*=\s*['\"]([^'\"]+)['\"])?",
            re.MULTILINE,
        )
        # Pattern for class-based views
        self.view_class_pattern = re.compile(
            r"class\s+(\w+View)\s*(?:\([^)]+\))?\s*:",
            re.MULTILINE,
        )
        # Pattern for view functions
        self.view_function_pattern = re.compile(
            r"def\s+(\w+)\s*\(\s*request",
            re.MULTILINE,
        )
        # Pattern for models
        self.model_pattern = re.compile(
            r"class\s+(\w+)\s*\([^)]*models\.Model",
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
        Extract Django artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for views, URLs, and models
        """
        # Extract URL patterns
        for match in self.path_pattern.finditer(content):
            url_path = match.group(1)
            view = match.group(2).strip()
            name = match.group(3) if match.group(3) else None

            start_pos = match.start()
            end_pos = self._find_path_end(content, start_pos)

            url_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"url:{url_path}:{view}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="django_url",
                content=url_content,
                metadata={
                    **parser_metadata,
                    "url_path": url_path,
                    "view": view,
                    "name": name,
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

        # Extract view classes
        for match in self.view_class_pattern.finditer(content):
            view_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_class_end(content, start_pos)

            view_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"view_class:{view_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="django_view",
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

        # Extract view functions
        for match in self.view_function_pattern.finditer(content):
            func_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_function_end(content, start_pos)

            view_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"view_function:{func_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="django_view",
                content=view_content,
                metadata={
                    **parser_metadata,
                    "view_name": func_name,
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
                artifact_type="django_model",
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

    def _find_path_end(self, content: str, start_pos: int) -> int:
        """Find end of path() call."""
        pos = start_pos
        paren_count = 0
        in_string = False
        string_char = None
        found_opening = False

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
                if char == "(":
                    paren_count += 1
                    found_opening = True
                elif char == ")":
                    paren_count -= 1
                    if found_opening and paren_count == 0:
                        return pos + 1

            pos += 1

        return len(content)

    def _find_class_end(self, content: str, start_pos: int) -> int:
        """Find end of class definition."""
        pos = start_pos
        indent_level = None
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
        indent_level = None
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
        return ["django_view", "django_url", "django_model"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Django code."""
        if not file_path.endswith(".py"):
            return False

        return (
            "django" in content.lower()
            or "from django" in content
            or "models.Model" in content
            or "path(" in content
        )

