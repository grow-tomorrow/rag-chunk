"""Laravel routes, controllers, and models extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class LaravelExtractor(ASTArtifactExtractor):
    """Extract Laravel routes, controllers, and models."""

    def __init__(self):
        """Initialize Laravel extractor."""
        # Pattern for Route:: calls
        self.route_pattern = re.compile(
            r"Route::(get|post|put|delete|patch)\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*\[([^\]]+)\]",
            re.MULTILINE,
        )
        # Pattern for controller classes
        self.controller_pattern = re.compile(
            r"class\s+(\w+Controller)\s+extends\s+Controller",
            re.MULTILINE,
        )
        # Pattern for model classes
        self.model_pattern = re.compile(
            r"class\s+(\w+)\s+extends\s+Model",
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
        Extract Laravel artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for routes, controllers, and models
        """
        # Extract routes
        for match in self.route_pattern.finditer(content):
            method = match.group(1).upper()
            path = match.group(2)
            controller = match.group(3).strip()

            start_pos = match.start()
            end_pos = match.end()

            route_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"{method}:{path}:{controller}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="laravel_route",
                content=route_content,
                metadata={
                    **parser_metadata,
                    "method": method,
                    "path": path,
                    "controller": controller,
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

        # Extract controllers
        for match in self.controller_pattern.finditer(content):
            controller_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_class_end(content, start_pos)

            controller_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"controller:{controller_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="laravel_controller",
                content=controller_content,
                metadata={
                    **parser_metadata,
                    "controller_name": controller_name,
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
                artifact_type="laravel_model",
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

            if char in ('"', "'") and (pos == 0 or content[pos - 1] != "\\"):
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

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["laravel_route", "laravel_controller", "laravel_model"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Laravel code."""
        if not file_path.endswith(".php"):
            return False

        return (
            "Route::" in content
            or "extends Controller" in content
            or "extends Model" in content
            or "Illuminate" in content
        )

