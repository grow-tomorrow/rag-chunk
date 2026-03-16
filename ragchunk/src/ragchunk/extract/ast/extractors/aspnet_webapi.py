"""ASP.NET Core Web API controller extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class ASPNetWebAPIExtractor(ASTArtifactExtractor):
    """Extract ASP.NET Core Web API controllers and endpoints."""

    def __init__(self):
        """Initialize ASP.NET Web API extractor."""
        # Pattern for API controllers
        self.controller_pattern = re.compile(
            r"class\s+(\w+Controller)\s*:\s*ControllerBase",
            re.MULTILINE,
        )
        # Pattern for [ApiController] attribute
        self.api_controller_pattern = re.compile(
            r"\[ApiController\]",
            re.MULTILINE,
        )
        # Pattern for HTTP method attributes
        self.http_method_pattern = re.compile(
            r"\[(HttpGet|HttpPost|HttpPut|HttpDelete|HttpPatch)\s*(?:\([^)]*\))?\]",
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
        Extract ASP.NET Web API artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for controllers and endpoints
        """
        # Extract controllers
        for match in self.controller_pattern.finditer(content):
            controller_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_class_end(content, start_pos)

            controller_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"webapi_controller:{controller_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="webapi_controller",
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

        # Extract endpoints
        for match in self.http_method_pattern.finditer(content):
            method = match.group(1).replace("Http", "").upper()
            start_pos = match.start()

            # Find associated method
            func_match = self._find_method_after_attribute(content, start_pos)
            if func_match:
                func_start = func_match.start()
                func_end = self._find_method_end(content, func_start)
                endpoint_content = content[func_start:func_end]
                start_line = content[:func_start].count("\n") + 1
                end_line = content[:func_end].count("\n") + 1
            else:
                endpoint_content = content[start_pos:match.end()]
                start_line = content[:start_pos].count("\n") + 1
                end_line = content[:match.end()].count("\n") + 1
                func_start = start_pos
                func_end = match.end()

            signature = f"{method}:endpoint"
            signature_quality = "weak"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="webapi_endpoint",
                content=endpoint_content,
                metadata={
                    **parser_metadata,
                    "method": method,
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
        method_match = re.search(r"^\s*(?:public\s+)?(?:ActionResult|ActionResult<[^>]+>)\s+(\w+)\s*\(", remaining, re.MULTILINE)
        return method_match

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
        return ["webapi_controller", "webapi_endpoint"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains ASP.NET Web API code."""
        if not file_path.endswith(".cs"):
            return False

        return (
            "[ApiController]" in content
            or ": ControllerBase" in content
            or "Microsoft.AspNetCore.Mvc" in content
        )

