"""Spring MVC request mapping and endpoint extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class SpringMVCExtractor(ASTArtifactExtractor):
    """Extract Spring MVC request mappings and endpoints."""

    def __init__(self):
        """Initialize Spring MVC extractor."""
        # Pattern for @RequestMapping
        self.request_mapping_pattern = re.compile(
            r"@RequestMapping\s*(?:\([^)]*\))?",
            re.MULTILINE,
        )
        # Pattern for @GetMapping, @PostMapping, etc.
        self.http_method_pattern = re.compile(
            r"@(Get|Post|Put|Delete|Patch)Mapping\s*(?:\([^)]*\))?",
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
        Extract Spring MVC artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for request mappings and endpoints
        """
        # Extract request mappings
        for match in self.request_mapping_pattern.finditer(content):
            start_pos = match.start()
            method_match = self._find_method_after_annotation(content, start_pos)
            if method_match:
                method_name = method_match.group(1)
                method_start = method_match.start()
                method_end = self._find_method_end(content, method_start)
                mapping_content = content[method_start:method_end]
                start_line = content[:method_start].count("\n") + 1
                end_line = content[:method_end].count("\n") + 1

                signature = f"request_mapping:{method_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="spring_request_mapping",
                    content=mapping_content,
                    metadata={
                        **parser_metadata,
                        "method_name": method_name,
                        "signature": signature,
                        "signature_quality": signature_quality,
                        "start_line": start_line,
                        "end_line": end_line,
                        "start_byte": method_start,
                        "end_byte": method_end,
                        "extractor_version": self.get_extractor_version(),
                    },
                )
                yield artifact

        # Extract HTTP method mappings
        for match in self.http_method_pattern.finditer(content):
            method_type = match.group(1).upper()
            start_pos = match.start()
            method_match = self._find_method_after_annotation(content, start_pos)
            if method_match:
                method_name = method_match.group(1)
                method_start = method_match.start()
                method_end = self._find_method_end(content, method_start)
                endpoint_content = content[method_start:method_end]
                start_line = content[:method_start].count("\n") + 1
                end_line = content[:method_end].count("\n") + 1

                signature = f"{method_type}:{method_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="spring_endpoint",
                    content=endpoint_content,
                    metadata={
                        **parser_metadata,
                        "method": method_type,
                        "method_name": method_name,
                        "signature": signature,
                        "signature_quality": signature_quality,
                        "start_line": start_line,
                        "end_line": end_line,
                        "start_byte": method_start,
                        "end_byte": method_end,
                        "extractor_version": self.get_extractor_version(),
                    },
                )
                yield artifact

    def _find_method_after_annotation(self, content: str, annotation_pos: int) -> re.Match | None:
        """Find method definition after annotation."""
        remaining = content[annotation_pos:]
        method_match = re.search(r"^\s*(?:public\s+)?(?:.*?)\s+(\w+)\s*\(", remaining, re.MULTILINE)
        return method_match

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
        return ["spring_request_mapping", "spring_endpoint"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Spring MVC code."""
        if not file_path.endswith(".java"):
            return False

        return (
            "@RequestMapping" in content
            or "@GetMapping" in content
            or "@PostMapping" in content
            or "org.springframework.web" in content
        )

