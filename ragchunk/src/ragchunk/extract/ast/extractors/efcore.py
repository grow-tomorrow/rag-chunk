"""Entity Framework Core DbContext and entity extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class EFCoreExtractor(ASTArtifactExtractor):
    """Extract EF Core DbContext and entities."""

    def __init__(self):
        """Initialize EF Core extractor."""
        # Pattern for DbContext classes
        self.dbcontext_pattern = re.compile(
            r"class\s+(\w+)\s*:\s*DbContext",
            re.MULTILINE,
        )
        # Pattern for DbSet properties
        self.dbset_pattern = re.compile(
            r"public\s+DbSet<(\w+)>\s+(\w+)\s*\{",
            re.MULTILINE,
        )
        # Pattern for entities with [Key]
        self.entity_pattern = re.compile(
            r"\[Key\]",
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
        Extract EF Core artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for DbContext and entities
        """
        # Extract DbContext
        for match in self.dbcontext_pattern.finditer(content):
            context_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_class_end(content, start_pos)

            context_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"dbcontext:{context_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="ef_dbcontext",
                content=context_content,
                metadata={
                    **parser_metadata,
                    "context_name": context_name,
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
            class_match = self._find_class_after_key(content, start_pos)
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
                artifact_type="ef_entity",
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

    def _find_class_after_key(self, content: str, key_pos: int) -> re.Match | None:
        """Find class definition after [Key] attribute."""
        remaining = content[key_pos:]
        class_match = re.search(r"^\s*class\s+(\w+)", remaining, re.MULTILINE)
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
        return ["ef_dbcontext", "ef_entity"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains EF Core code."""
        if not file_path.endswith(".cs"):
            return False

        return (
            ": DbContext" in content
            or "DbSet<" in content
            or "Microsoft.EntityFrameworkCore" in content
        )

