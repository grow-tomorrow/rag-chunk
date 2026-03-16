"""Angular component, service, and module extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class AngularExtractor(ASTArtifactExtractor):
    """Extract Angular components, services, and modules."""

    def __init__(self):
        """Initialize Angular extractor."""
        # Pattern for @Component
        self.component_pattern = re.compile(
            r"@Component\s*\([^)]+\)",
            re.MULTILINE,
        )
        # Pattern for @Injectable
        self.service_pattern = re.compile(
            r"@Injectable\s*\([^)]*\)",
            re.MULTILINE,
        )
        # Pattern for @NgModule
        self.module_pattern = re.compile(
            r"@NgModule\s*\([^)]+\)",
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
        Extract Angular artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for components, services, and modules
        """
        # Extract components
        for match in self.component_pattern.finditer(content):
            start_pos = match.start()
            class_match = self._find_class_after_decorator(content, start_pos)
            if class_match:
                class_name = class_match.group(1)
                class_start = class_match.start()
                class_end = self._find_class_end(content, class_start)
                component_content = content[class_start:class_end]
                start_line = content[:class_start].count("\n") + 1
                end_line = content[:class_end].count("\n") + 1

                signature = f"component:{class_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="angular_component",
                    content=component_content,
                    metadata={
                        **parser_metadata,
                        "component_name": class_name,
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

        # Extract services
        for match in self.service_pattern.finditer(content):
            start_pos = match.start()
            class_match = self._find_class_after_decorator(content, start_pos)
            if class_match:
                class_name = class_match.group(1)
                class_start = class_match.start()
                class_end = self._find_class_end(content, class_start)
                service_content = content[class_start:class_end]
                start_line = content[:class_start].count("\n") + 1
                end_line = content[:class_end].count("\n") + 1

                signature = f"service:{class_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="angular_service",
                    content=service_content,
                    metadata={
                        **parser_metadata,
                        "service_name": class_name,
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

        # Extract modules
        for match in self.module_pattern.finditer(content):
            start_pos = match.start()
            class_match = self._find_class_after_decorator(content, start_pos)
            if class_match:
                class_name = class_match.group(1)
                class_start = class_match.start()
                class_end = self._find_class_end(content, class_start)
                module_content = content[class_start:class_end]
                start_line = content[:class_start].count("\n") + 1
                end_line = content[:class_end].count("\n") + 1

                signature = f"module:{class_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="angular_module",
                    content=module_content,
                    metadata={
                        **parser_metadata,
                        "module_name": class_name,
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

    def _find_class_after_decorator(self, content: str, decorator_pos: int) -> re.Match | None:
        """Find class definition after decorator."""
        remaining = content[decorator_pos:]
        class_match = re.search(r"^\s*export\s+class\s+(\w+)", remaining, re.MULTILINE)
        return class_match

    def _find_class_end(self, content: str, start_pos: int) -> int:
        """Find end of class definition."""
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
        return ["angular_component", "angular_service", "angular_module"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Angular code."""
        if not file_path.endswith((".ts", ".js")):
            return False

        return (
            "@angular" in content
            or "@Component" in content
            or "@Injectable" in content
            or "@NgModule" in content
        )

