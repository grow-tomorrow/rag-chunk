"""Flask route and blueprint extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class FlaskExtractor(ASTArtifactExtractor):
    """Extract Flask routes and blueprints."""

    def __init__(self):
        """Initialize Flask extractor."""
        # Pattern for @app.route decorator
        self.route_pattern = re.compile(
            r"@(?:app|bp|blueprint)\.route\s*\(\s*['\"]([^'\"]+)['\"]\s*(?:,\s*methods\s*=\s*\[([^\]]+)\])?",
            re.MULTILINE,
        )
        # Pattern for Blueprint definition
        self.blueprint_pattern = re.compile(
            r"(?:^|\n)\s*(\w+)\s*=\s*Blueprint\s*\(",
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
        Extract Flask routes and blueprints from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for routes and blueprints
        """
        # Extract routes
        for match in self.route_pattern.finditer(content):
            route_path = match.group(1)
            methods_str = match.group(2) if match.group(2) else "GET"
            methods = [m.strip().strip("'\"") for m in methods_str.split(",")] if methods_str else ["GET"]

            # Find the function definition after the decorator
            start_pos = match.start()
            func_match = self._find_function_after_decorator(content, start_pos)
            if not func_match:
                continue

            func_start = func_match.start()
            func_end = self._find_function_end(content, func_start)

            route_content = content[func_start:func_end]
            start_line = content[:func_start].count("\n") + 1
            end_line = content[:func_end].count("\n") + 1

            # Generate signature
            signature = self._generate_route_signature(methods, route_path)
            signature_quality = "strong" if route_path else "weak"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="flask_route",
                content=route_content,
                metadata={
                    **parser_metadata,
                    "methods": methods,
                    "path": route_path,
                    "route": route_path,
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

        # Extract blueprints
        for match in self.blueprint_pattern.finditer(content):
            blueprint_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_blueprint_end(content, start_pos)

            blueprint_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"blueprint:{blueprint_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="flask_blueprint",
                content=blueprint_content,
                metadata={
                    **parser_metadata,
                    "blueprint_name": blueprint_name,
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

    def _find_function_after_decorator(self, content: str, decorator_pos: int) -> re.Match | None:
        """Find function definition after decorator."""
        # Look for def after decorator
        remaining = content[decorator_pos:]
        func_match = re.search(r"^\s*def\s+(\w+)\s*\(", remaining, re.MULTILINE)
        return func_match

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

    def _find_blueprint_end(self, content: str, start_pos: int) -> int:
        """Find end of Blueprint definition."""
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
                        # Look for newline or semicolon
                        pos += 1
                        while pos < len(content) and content[pos] in " \t":
                            pos += 1
                        if pos < len(content) and content[pos] in "\n;":
                            return pos + 1
                        return pos

            pos += 1

        return len(content)

    def _generate_route_signature(self, methods: list, path: str) -> str:
        """Generate signature for route."""
        method_str = ",".join(sorted(methods))
        return f"{method_str}:{path}"

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["flask_route", "flask_blueprint"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Flask code."""
        if not file_path.endswith(".py"):
            return False

        return "flask" in content.lower() or "Blueprint" in content or "@app.route" in content or "@bp.route" in content

