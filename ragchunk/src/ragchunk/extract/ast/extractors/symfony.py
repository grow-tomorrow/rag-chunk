"""Symfony routes, controllers, and entities extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class SymfonyExtractor(ASTArtifactExtractor):
    """Extract Symfony routes, controllers, and entities."""

    def __init__(self):
        """Initialize Symfony extractor."""
        # Pattern for #[Route( attributes
        self.route_attr_pattern = re.compile(
            r"#\[Route\s*\(\s*['\"]([^'\"]+)['\"]",
            re.MULTILINE,
        )
        # Pattern for controller classes
        self.controller_pattern = re.compile(
            r"class\s+(\w+Controller)\s+extends\s+AbstractController",
            re.MULTILINE,
        )
        # Pattern for entities
        self.entity_pattern = re.compile(
            r"#\[ORM\\Entity\]",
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
        Extract Symfony artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for routes, controllers, and entities
        """
        # Extract routes
        for match in self.route_attr_pattern.finditer(content):
            path = match.group(1)
            start_pos = match.start()

            # Find associated method/class
            func_match = self._find_function_after_route(content, start_pos)
            if func_match:
                func_start = func_match.start()
                func_end = self._find_function_end(content, func_start)
                route_content = content[func_start:func_end]
                start_line = content[:func_start].count("\n") + 1
                end_line = content[:func_end].count("\n") + 1
            else:
                route_content = content[start_pos:match.end()]
                start_line = content[:start_pos].count("\n") + 1
                end_line = content[:match.end()].count("\n") + 1
                func_start = start_pos
                func_end = match.end()

            signature = f"route:{path}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="symfony_route",
                content=route_content,
                metadata={
                    **parser_metadata,
                    "path": path,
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
                artifact_type="symfony_controller",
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

        # Extract entities
        for match in self.entity_pattern.finditer(content):
            start_pos = match.start()

            # Find class definition
            class_match = self._find_class_after_entity(content, start_pos)
            if class_match:
                class_start = class_match.start()
                class_end = self._find_class_end(content, class_start)
                entity_content = content[class_start:class_end]
                start_line = content[:class_start].count("\n") + 1
                end_line = content[:class_end].count("\n") + 1
            else:
                entity_content = content[start_pos:match.end()]
                start_line = content[:start_pos].count("\n") + 1
                end_line = content[:match.end()].count("\n") + 1
                class_start = start_pos
                class_end = match.end()

            # Extract class name
            class_name_match = re.search(r"class\s+(\w+)", entity_content)
            class_name = class_name_match.group(1) if class_name_match else "Unknown"

            signature = f"entity:{class_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="symfony_entity",
                content=entity_content,
                metadata={
                    **parser_metadata,
                    "entity_name": class_name,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_byte": class_start,
                    "end_byte": class_end,
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

    def _find_function_after_route(self, content: str, route_pos: int) -> re.Match | None:
        """Find function definition after route attribute."""
        remaining = content[route_pos:]
        func_match = re.search(r"^\s*(?:public\s+)?function\s+(\w+)\s*\(", remaining, re.MULTILINE)
        return func_match

    def _find_class_after_entity(self, content: str, entity_pos: int) -> re.Match | None:
        """Find class definition after entity attribute."""
        remaining = content[entity_pos:]
        class_match = re.search(r"^\s*class\s+(\w+)", remaining, re.MULTILINE)
        return class_match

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

            if char in ('"', "'") and (pos == 0 or content[pos - 1] != "\\"):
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
        return ["symfony_route", "symfony_controller", "symfony_entity"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Symfony code."""
        if not file_path.endswith(".php"):
            return False

        return (
            "#[Route" in content
            or "AbstractController" in content
            or "#[ORM\\Entity]" in content
            or "Symfony" in content
        )

