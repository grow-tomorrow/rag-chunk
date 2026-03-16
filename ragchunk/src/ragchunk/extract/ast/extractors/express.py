"""Express route extractor."""

import re
from typing import Iterator, Optional

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class ExpressRouteExtractor(ASTArtifactExtractor):
    """Extract Express route registrations."""

    def __init__(self):
        """Initialize Express route extractor."""
        # Pattern for express routes: app.get/post/put/delete/etc('path', handler)
        self.route_pattern = re.compile(
            r"(?:app|router|express\(\))\.(get|post|put|delete|patch|all)\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*([^,)]+)\s*\)",
            re.MULTILINE,
        )
        # Pattern for route with array of handlers
        self.route_array_pattern = re.compile(
            r"(?:app|router|express\(\))\.(get|post|put|delete|patch|all)\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*\[([^\]]+)\]\s*\)",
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
        Extract Express routes from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for each route
        """
        # Find all route registrations
        for match in self.route_pattern.finditer(content):
            method = match.group(1)
            path = match.group(2)
            handler = match.group(3).strip()

            # Find the full route registration span
            start_pos = match.start()
            end_pos = self._find_route_end(content, start_pos)

            # Extract route content
            route_content = content[start_pos:end_pos]

            # Generate signature
            signature = self._generate_signature(method, path, handler)
            signature_quality = "strong" if path and handler else "weak"

            # Get line numbers
            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            # Create artifact
            artifact = Artifact(
                artifact_id="",  # Will be set by caller with proper hashing
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="express_route",
                content=route_content,
                metadata={
                    **parser_metadata,
                    "method": method,
                    "path": path,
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

        # Also check for array-style routes
        for match in self.route_array_pattern.finditer(content):
            method = match.group(1)
            path = match.group(2)
            handlers_str = match.group(3)

            start_pos = match.start()
            end_pos = self._find_route_end(content, start_pos)

            route_content = content[start_pos:end_pos]
            signature = self._generate_signature(method, path, handlers_str)
            signature_quality = "weak"  # Array handlers harder to resolve

            start_line = content[:start_pos].count("\n") + 1
            end_line = content[:end_pos].count("\n") + 1

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="express_route",
                content=route_content,
                metadata={
                    **parser_metadata,
                    "method": method,
                    "path": path,
                    "handlers": handlers_str,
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

    def _find_route_end(self, content: str, start_pos: int) -> int:
        """Find end of route registration."""
        # Look for closing paren and semicolon/newline
        pos = start_pos
        paren_count = 0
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
                if char == "(":
                    paren_count += 1
                elif char == ")":
                    paren_count -= 1
                    if paren_count == 0:
                        # Found closing paren, look for semicolon or newline
                        pos += 1
                        while pos < len(content) and content[pos] in " \t":
                            pos += 1
                        if pos < len(content) and content[pos] in ";\n":
                            return pos + 1
                        return pos

            pos += 1

        return len(content)

    def _generate_signature(self, method: str, path: str, handler: str) -> str:
        """Generate signature for route."""
        # Normalize handler (remove whitespace, extract function name if possible)
        handler_clean = handler.strip()
        # Try to extract function name
        func_match = re.search(r"(\w+)\s*(?:\(|=>)", handler_clean)
        handler_name = func_match.group(1) if func_match else handler_clean[:20]

        return f"{method.upper()}:{path}:{handler_name}"

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["express_route"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Express routes."""
        # Check file extension
        if not file_path.endswith((".js", ".ts", ".mjs", ".cjs")):
            return False

        # Check for express/router usage
        return "express" in content.lower() or "router" in content.lower()

