"""Spring Data JPA entity and repository extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class SpringJPAExtractor(ASTArtifactExtractor):
    """Extract Spring Data JPA entities and repositories."""

    def __init__(self):
        """Initialize Spring JPA extractor."""
        # Pattern for @Entity
        self.entity_pattern = re.compile(
            r"@Entity",
            re.MULTILINE,
        )
        # Pattern for JpaRepository
        self.repository_pattern = re.compile(
            r"extends\s+JpaRepository<[^>]+>",
            re.MULTILINE,
        )
        # Pattern for @Query
        self.query_pattern = re.compile(
            r"@Query\s*\(\s*['\"]([^'\"]+)['\"]",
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
        Extract Spring JPA artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for entities and repositories
        """
        # Extract entities
        for match in self.entity_pattern.finditer(content):
            start_pos = match.start()
            class_match = self._find_class_after_annotation(content, start_pos)
            if class_match:
                class_name = class_match.group(1)
                class_start = class_match.start()
                class_end = self._find_class_end(content, class_start)
                entity_content = content[class_start:class_end]
                start_line = content[:class_start].count("\n") + 1
                end_line = content[:class_end].count("\n") + 1

                signature = f"entity:{class_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="jpa_entity",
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

        # Extract repositories
        for match in self.repository_pattern.finditer(content):
            start_pos = match.start()
            interface_match = self._find_interface_before_extends(content, start_pos)
            if interface_match:
                interface_name = interface_match.group(1)
                interface_start = interface_match.start()
                interface_end = self._find_interface_end(content, interface_start)
                repository_content = content[interface_start:interface_end]
                start_line = content[:interface_start].count("\n") + 1
                end_line = content[:interface_end].count("\n") + 1

                signature = f"repository:{interface_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="jpa_repository",
                    content=repository_content,
                    metadata={
                        **parser_metadata,
                        "repository_name": interface_name,
                        "signature": signature,
                        "signature_quality": signature_quality,
                        "start_line": start_line,
                        "end_line": end_line,
                        "start_byte": interface_start,
                        "end_byte": interface_end,
                        "extractor_version": self.get_extractor_version(),
                    },
                )
                yield artifact

        # Extract queries
        for match in self.query_pattern.finditer(content):
            query = match.group(1)
            start_pos = match.start()
            method_match = self._find_method_after_annotation(content, start_pos)
            if method_match:
                method_name = method_match.group(1)
                method_start = method_match.start()
                method_end = self._find_method_end(content, method_start)
                query_content = content[method_start:method_end]
                start_line = content[:method_start].count("\n") + 1
                end_line = content[:method_end].count("\n") + 1
            else:
                query_content = content[start_pos:match.end()]
                start_line = content[:start_pos].count("\n") + 1
                end_line = content[:match.end()].count("\n") + 1
                method_start = start_pos
                method_end = match.end()

            signature = f"query:{query[:50]}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="jpa_query",
                content=query_content,
                metadata={
                    **parser_metadata,
                    "query": query,
                    "method_name": method_name if method_match else None,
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

    def _find_class_after_annotation(self, content: str, annotation_pos: int) -> re.Match | None:
        """Find class definition after annotation."""
        remaining = content[annotation_pos:]
        class_match = re.search(r"^\s*(?:public\s+)?class\s+(\w+)", remaining, re.MULTILINE)
        return class_match

    def _find_interface_before_extends(self, content: str, extends_pos: int) -> re.Match | None:
        """Find interface definition before extends."""
        before = content[:extends_pos]
        interface_match = re.search(r"interface\s+(\w+)\s+", before)
        return interface_match

    def _find_method_after_annotation(self, content: str, annotation_pos: int) -> re.Match | None:
        """Find method definition after annotation."""
        remaining = content[annotation_pos:]
        method_match = re.search(r"^\s*(?:.*?)\s+(\w+)\s*\(", remaining, re.MULTILINE)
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

    def _find_interface_end(self, content: str, start_pos: int) -> int:
        """Find end of interface definition."""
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
        return ["jpa_entity", "jpa_repository", "jpa_query"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Spring JPA code."""
        if not file_path.endswith(".java"):
            return False

        return (
            "@Entity" in content
            or "JpaRepository" in content
            or "@Query" in content
            or "org.springframework.data.jpa" in content
        )

