"""Vue component and composable extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class VueExtractor(ASTArtifactExtractor):
    """Extract Vue components and composables."""

    def __init__(self):
        """Initialize Vue extractor."""
        # Pattern for defineComponent
        self.component_pattern = re.compile(
            r"defineComponent\s*\(",
            re.MULTILINE,
        )
        # Pattern for composables (use prefix)
        self.composable_pattern = re.compile(
            r"function\s+(use\w+)\s*\(",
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
        Extract Vue artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for components and composables
        """
        # Extract script section
        script_match = re.search(r"<script[^>]*>([\s\S]*?)</script>", content)
        if not script_match:
            return

        script_content = script_match.group(1)

        # Extract components
        for match in self.component_pattern.finditer(script_content):
            start_pos = script_match.start() + script_match.start(1) + match.start()
            end_pos = self._find_component_end(script_content, match.start())

            component_content = script_content[match.start():end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:start_pos + len(component_content)].count("\n") + 1

            signature = "component:vue"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="vue_component",
                content=component_content,
                metadata={
                    **parser_metadata,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_byte": start_pos,
                    "end_byte": start_pos + len(component_content),
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

        # Extract composables
        for match in self.composable_pattern.finditer(script_content):
            composable_name = match.group(1)
            start_pos = script_match.start() + script_match.start(1) + match.start()
            func_start = match.start()
            func_end = self._find_function_end(script_content, func_start)

            composable_content = script_content[func_start:func_end]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:start_pos + len(composable_content)].count("\n") + 1

            signature = f"composable:{composable_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="vue_composable",
                content=composable_content,
                metadata={
                    **parser_metadata,
                    "composable_name": composable_name,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": start_line,
                    "end_line": end_line,
                    "start_byte": start_pos,
                    "end_byte": start_pos + len(composable_content),
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

    def _find_component_end(self, content: str, start_pos: int) -> int:
        """Find end of defineComponent call."""
        pos = start_pos
        paren_count = 0
        found_opening = False

        while pos < len(content):
            char = content[pos]

            if char == "(":
                paren_count += 1
                found_opening = True
            elif char == ")":
                paren_count -= 1
                if found_opening and paren_count == 0:
                    return pos + 1

            pos += 1

        return len(content)

    def _find_function_end(self, content: str, start_pos: int) -> int:
        """Find end of function definition."""
        pos = start_pos
        in_string = False
        string_char = None
        brace_count = 0
        found_opening = False

        while pos < len(content):
            char = content[pos]

            if char in ('"', "'", "`") and (pos == 0 or content[pos - 1] != "\\"):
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
        return ["vue_component", "vue_composable"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file is a Vue component."""
        if not file_path.endswith(".vue"):
            return False

        return "<script" in content and "vue" in content.lower()

