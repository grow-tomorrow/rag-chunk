"""WordPress hooks, shortcodes, and REST routes extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class WordPressExtractor(ASTArtifactExtractor):
    """Extract WordPress actions, filters, shortcodes, and REST routes."""

    def __init__(self):
        """Initialize WordPress extractor."""
        # Pattern for add_action
        self.action_pattern = re.compile(
            r"add_action\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]?([^'\")]+)['\"]?",
            re.MULTILINE,
        )
        # Pattern for add_filter
        self.filter_pattern = re.compile(
            r"add_filter\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]?([^'\")]+)['\"]?",
            re.MULTILINE,
        )
        # Pattern for add_shortcode
        self.shortcode_pattern = re.compile(
            r"add_shortcode\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]?([^'\")]+)['\"]?",
            re.MULTILINE,
        )
        # Pattern for register_rest_route
        self.rest_route_pattern = re.compile(
            r"register_rest_route\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]",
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
        Extract WordPress artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for hooks, shortcodes, and REST routes
        """
        # Extract actions
        for match in self.action_pattern.finditer(content):
            hook_name = match.group(1)
            handler = match.group(2).strip().strip("'\"")
            start_pos = match.start()
            end_pos = match.end()

            hook_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"action:{hook_name}:{handler}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="wp_action",
                content=hook_content,
                metadata={
                    **parser_metadata,
                    "hook_name": hook_name,
                    "handler": handler,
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

        # Extract filters
        for match in self.filter_pattern.finditer(content):
            filter_name = match.group(1)
            handler = match.group(2).strip().strip("'\"")
            start_pos = match.start()
            end_pos = match.end()

            filter_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"filter:{filter_name}:{handler}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="wp_filter",
                content=filter_content,
                metadata={
                    **parser_metadata,
                    "filter_name": filter_name,
                    "handler": handler,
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

        # Extract shortcodes
        for match in self.shortcode_pattern.finditer(content):
            shortcode_name = match.group(1)
            handler = match.group(2).strip().strip("'\"")
            start_pos = match.start()
            end_pos = match.end()

            shortcode_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"shortcode:{shortcode_name}:{handler}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="wp_shortcode",
                content=shortcode_content,
                metadata={
                    **parser_metadata,
                    "shortcode_name": shortcode_name,
                    "handler": handler,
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

        # Extract REST routes
        for match in self.rest_route_pattern.finditer(content):
            namespace = match.group(1)
            route = match.group(2)
            start_pos = match.start()
            end_pos = self._find_rest_route_end(content, start_pos)

            route_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"rest_route:{namespace}:{route}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="wp_rest_route",
                content=route_content,
                metadata={
                    **parser_metadata,
                    "namespace": namespace,
                    "route": route,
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

    def _find_rest_route_end(self, content: str, start_pos: int) -> int:
        """Find end of register_rest_route call."""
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

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["wp_action", "wp_filter", "wp_shortcode", "wp_rest_route"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains WordPress code."""
        if not file_path.endswith(".php"):
            return False

        return (
            "add_action" in content
            or "add_filter" in content
            or "add_shortcode" in content
            or "register_rest_route" in content
            or "WP_" in content
        )

