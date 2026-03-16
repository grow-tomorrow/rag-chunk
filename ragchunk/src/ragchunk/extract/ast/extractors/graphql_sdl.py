"""GraphQL SDL extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class GraphQLSDLExtractor(ASTArtifactExtractor):
    """Extract GraphQL types, queries, mutations, and resolvers."""

    def __init__(self):
        """Initialize GraphQL SDL extractor."""
        # Pattern for type definitions
        self.type_pattern = re.compile(
            r"type\s+(\w+)\s*\{",
            re.MULTILINE,
        )
        # Pattern for query definitions
        self.query_pattern = re.compile(
            r"type\s+Query\s*\{",
            re.MULTILINE,
        )
        # Pattern for mutation definitions
        self.mutation_pattern = re.compile(
            r"type\s+Mutation\s*\{",
            re.MULTILINE,
        )
        # Pattern for schema definition
        self.schema_pattern = re.compile(
            r"schema\s*\{",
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
        Extract GraphQL SDL artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for types, queries, mutations, and schema
        """
        # Extract types
        for match in self.type_pattern.finditer(content):
            type_name = match.group(1)
            start_pos = match.start()
            end_pos = self._find_type_end(content, start_pos)

            type_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            artifact_type = "graphql_query" if type_name == "Query" else "graphql_mutation" if type_name == "Mutation" else "graphql_type"
            signature = f"type:{type_name}"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type=artifact_type,
                content=type_content,
                metadata={
                    **parser_metadata,
                    "type_name": type_name,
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

        # Extract schema
        for match in self.schema_pattern.finditer(content):
            start_pos = match.start()
            end_pos = self._find_type_end(content, start_pos)

            schema_content = content[start_pos:end_pos]
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            signature = "schema:root"
            signature_quality = "strong"

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="graphql_schema",
                content=schema_content,
                metadata={
                    **parser_metadata,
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

    def _find_type_end(self, content: str, start_pos: int) -> int:
        """Find end of GraphQL type definition."""
        pos = start_pos
        brace_count = 0
        found_opening = False
        in_string = False
        string_char = None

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
        return ["graphql_type", "graphql_query", "graphql_mutation", "graphql_schema"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains GraphQL SDL."""
        if not file_path.endswith(".graphql"):
            return False

        return (
            "type " in content
            or "schema {" in content
            or "query" in content.lower()
            or "mutation" in content.lower()
        )

