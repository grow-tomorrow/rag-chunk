"""ASP.NET Core MVC controller and action extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class ASPNetMVCExtractor(ASTArtifactExtractor):
    """Extract ASP.NET Core MVC controllers and actions."""

    def __init__(self):
        """Initialize ASP.NET MVC extractor."""
        # Pattern for controller classes
        self.controller_pattern = re.compile(
            r"class\s+(\w+Controller)\s*:\s*Controller",
            re.MULTILINE,
        )
        # Pattern for HTTP method attributes
        self.http_method_pattern = re.compile(
            r"\[(HttpGet|HttpPost|HttpPut|HttpDelete|HttpPatch)\s*(?:\([^)]*\))?\]",
            re.MULTILINE,
        )
        # Pattern for Route attributes
        self.route_pattern = re.compile(
            r"\[Route\s*\(\s*['\"]([^'\"]+)['\"]",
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
        Extract ASP.NET MVC artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for controllers and actions
        """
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
                artifact_type="aspnet_controller",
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

        # Extract actions with HTTP methods
        for match in self.http_method_pattern.finditer(content):
            method = match.group(1).replace("Http", "").upper()
            start_pos = match.start()

            # Find associated method
            func_match = self._find_method_after_attribute(content, start_pos)
            if func_match:
                func_start = func_match.start()
                func_end = self._find_method_end(content, func_start)
                action_content = content[func_start:func_end]
                start_line = content[:func_start].count("\n") + 1
                end_line = content[:func_end].count("\n") + 1
            else:
                action_content = content[start_pos:match.end()]
                start_line = content[:start_pos].count("\n") + 1
                end_line = content[:match.end()].count("\n") + 1
                func_start = start_pos
                func_end = match.end()

            # Try to find route
            route_match = self._find_route_before_method(content, start_pos)
            route = route_match.group(1) if route_match else None

            signature = f"{method}:{route or 'unknown'}"
            signature_quality = "strong" if route else "weak"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="aspnet_action",
                content=action_content,
                metadata={
                    **parser_metadata,
                    "method": method,
                    "route": route,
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

    def _find_method_after_attribute(self, content: str, attr_pos: int) -> re.Match | None:
        """Find method definition after attribute."""
        remaining = content[attr_pos:]
        method_match = re.search(r"^\s*(?:public\s+)?(?:IActionResult|ActionResult|IResult)\s+(\w+)\s*\(", remaining, re.MULTILINE)
        return method_match

    def _find_route_before_method(self, content: str, method_pos: int) -> re.Match | None:
        """Find Route attribute before method."""
        # Look backwards from method position
        before = content[:method_pos]
        route_match = re.search(r"\[Route\s*\(\s*['\"]([^'\"]+)['\"]", before)
        return route_match

    def _find_class_end(self, content: str, start_pos: int) -> int:
        """Find end of class definition."""
        pos = start_pos
        in_string = False
        string_char = None
        brace_count = 0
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
                if char == "{":
                    brace_count += 1
                    found_opening = True
                elif char == "}":
                    brace_count -= 1
                    if found_opening and brace_count == 0:
                        return pos + 1

            pos += 1

        return len(content)

    def _find_method_end(self, content: str, start_pos: int) -> int:
        """Find end of method definition."""
        pos = start_pos
        in_string = False
        string_char = None
        brace_count = 0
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
                if char == "{":
                    brace_count += 1
                    found_opening = True
                elif char == "}":
                    brace_count -= 1
                    if found_opening and brace_count == 0:
                        return pos + 1

            pos += 1

        return len(content)

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["aspnet_controller", "aspnet_action", "aspnet_route"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains ASP.NET MVC code."""
        if not file_path.endswith(".cs"):
            return False

        return (
            ": Controller" in content
            or "[HttpGet]" in content
            or "[HttpPost]" in content
            or "Microsoft.AspNetCore.Mvc" in content
        )

