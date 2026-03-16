"""Spring Boot controller, service, and repository extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class SpringBootExtractor(ASTArtifactExtractor):
    """Extract Spring Boot controllers, services, and repositories."""

    def __init__(self):
        """Initialize Spring Boot extractor."""
        # Pattern for @RestController
        self.controller_pattern = re.compile(
            r"@RestController",
            re.MULTILINE,
        )
        # Pattern for @Service
        self.service_pattern = re.compile(
            r"@Service",
            re.MULTILINE,
        )
        # Pattern for @Repository
        self.repository_pattern = re.compile(
            r"@Repository",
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
        Extract Spring Boot artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for controllers, services, and repositories
        """
        # Extract controllers
        for match in self.controller_pattern.finditer(content):
            start_pos = match.start()
            class_match = self._find_class_after_annotation(content, start_pos)
            if class_match:
                class_name = class_match.group(1)
                class_start = class_match.start()
                class_end = self._find_class_end(content, class_start)
                controller_content = content[class_start:class_end]
                start_line = content[:class_start].count("\n") + 1
                end_line = content[:class_end].count("\n") + 1

                signature = f"controller:{class_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="spring_controller",
                    content=controller_content,
                    metadata={
                        **parser_metadata,
                        "controller_name": class_name,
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
            class_match = self._find_class_after_annotation(content, start_pos)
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
                    artifact_type="spring_service",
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

        # Extract repositories
        for match in self.repository_pattern.finditer(content):
            start_pos = match.start()
            class_match = self._find_class_after_annotation(content, start_pos)
            if class_match:
                class_name = class_match.group(1)
                class_start = class_match.start()
                class_end = self._find_class_end(content, class_start)
                repository_content = content[class_start:class_end]
                start_line = content[:class_start].count("\n") + 1
                end_line = content[:class_end].count("\n") + 1

                signature = f"repository:{class_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="spring_repository",
                    content=repository_content,
                    metadata={
                        **parser_metadata,
                        "repository_name": class_name,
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

    def _find_class_after_annotation(self, content: str, annotation_pos: int) -> re.Match | None:
        """Find class definition after annotation."""
        remaining = content[annotation_pos:]
        class_match = re.search(r"^\s*(?:public\s+)?class\s+(\w+)", remaining, re.MULTILINE)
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
        return ["spring_controller", "spring_service", "spring_repository"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Spring Boot code."""
        if not file_path.endswith(".java"):
            return False

        return (
            "@RestController" in content
            or "@Service" in content
            or "@Repository" in content
            or "org.springframework" in content
        )

