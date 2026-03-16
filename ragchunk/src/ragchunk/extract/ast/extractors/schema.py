"""Schema definition extractor (Zod, Joi, TypeBox)."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class SchemaExtractor(ASTArtifactExtractor):
    """Extract schema definitions (Zod, Joi, TypeBox)."""

    def __init__(self):
        """Initialize schema extractor."""
        # Pattern for Zod: export const SchemaName = z.object({...})
        self.zod_pattern = re.compile(
            r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*z\.(object|string|number|boolean|array|enum|union)",
            re.MULTILINE,
        )
        # Pattern for Joi: export const SchemaName = Joi.object({...})
        self.joi_pattern = re.compile(
            r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*Joi\.(object|string|number|boolean|array)",
            re.MULTILINE,
        )
        # Pattern for TypeBox: export const SchemaName = Type.Object({...})
        self.typebox_pattern = re.compile(
            r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*Type\.(Object|String|Number|Boolean|Array)",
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
        Extract schema definitions from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for each schema
        """
        # Extract Zod schemas
        for match in self.zod_pattern.finditer(content):
            schema_name = match.group(1)
            schema_type = match.group(2)

            start_pos = match.start()
            end_pos = self._find_schema_end(content, start_pos)

            schema_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"zod:{schema_name}:{schema_type}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="schema_definition",
                content=schema_content,
                metadata={
                    **parser_metadata,
                    "schema_name": schema_name,
                    "library": "zod",
                    "schema_type": schema_type,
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

        # Extract Joi schemas
        for match in self.joi_pattern.finditer(content):
            schema_name = match.group(1)
            schema_type = match.group(2)

            start_pos = match.start()
            end_pos = self._find_schema_end(content, start_pos)

            schema_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"joi:{schema_name}:{schema_type}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="schema_definition",
                content=schema_content,
                metadata={
                    **parser_metadata,
                    "schema_name": schema_name,
                    "library": "joi",
                    "schema_type": schema_type,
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

        # Extract TypeBox schemas
        for match in self.typebox_pattern.finditer(content):
            schema_name = match.group(1)
            schema_type = match.group(2)

            start_pos = match.start()
            end_pos = self._find_schema_end(content, start_pos)

            schema_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = f"typebox:{schema_name}:{schema_type}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="schema_definition",
                content=schema_content,
                metadata={
                    **parser_metadata,
                    "schema_name": schema_name,
                    "library": "typebox",
                    "schema_type": schema_type,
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

    def _find_schema_end(self, content: str, start_pos: int) -> int:
        """Find end of schema definition."""
        pos = start_pos
        paren_count = 0
        brace_count = 0
        in_string = False
        string_char = None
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
                if char == "(":
                    paren_count += 1
                    found_opening = True
                elif char == ")":
                    paren_count -= 1
                    if found_opening and paren_count == 0:
                        # Look for semicolon or newline
                        pos += 1
                        while pos < len(content) and content[pos] in " \t":
                            pos += 1
                        if pos < len(content) and content[pos] in ";\n":
                            return pos + 1
                        return pos
                elif char == "{":
                    brace_count += 1
                    found_opening = True
                elif char == "}":
                    brace_count -= 1
                    if found_opening and brace_count == 0:
                        pos += 1
                        while pos < len(content) and content[pos] in " \t":
                            pos += 1
                        if pos < len(content) and content[pos] in ";\n":
                            return pos + 1
                        return pos

            pos += 1

        return len(content)

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["schema_definition"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains schema definitions."""
        # Check file extension
        if not file_path.endswith((".js", ".ts", ".mjs", ".cjs")):
            return False

        # Check for schema library usage
        return (
            "z." in content
            or "from 'zod'" in content
            or "Joi." in content
            or "from 'joi'" in content
            or "Type." in content
            or "from '@sinclair/typebox'" in content
        )

