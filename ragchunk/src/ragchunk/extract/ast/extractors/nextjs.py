"""Next.js pages, API routes, and server actions extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class NextJSExtractor(ASTArtifactExtractor):
    """Extract Next.js pages, API routes, and server actions."""

    def __init__(self):
        """Initialize Next.js extractor."""
        # Pattern for getServerSideProps
        self.ssr_pattern = re.compile(
            r"export\s+(?:const\s+)?getServerSideProps",
            re.MULTILINE,
        )
        # Pattern for "use server"
        self.server_action_pattern = re.compile(
            r"['\"]use\s+server['\"]",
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
        Extract Next.js artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for pages, API routes, and server actions
        """
        # Detect page vs API route
        is_api_route = "/api/" in file_path or file_path.endswith("route.ts") or file_path.endswith("route.js")
        is_page = "page.tsx" in file_path or "page.ts" in file_path or "page.jsx" in file_path or "page.js" in file_path

        if is_page:
            # Extract page component
            page_match = re.search(r"export\s+default\s+function\s+(\w+)", content)
            if page_match:
                page_name = page_match.group(1)
                start_pos = page_match.start()
                end_pos = self._find_function_end(content, start_pos)

                page_content = content[start_pos:end_pos]
                start_line = content[:start_pos].count("\n") + 1
                end_line = content[:end_pos].count("\n") + 1

                signature = f"page:{page_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="nextjs_page",
                    content=page_content,
                    metadata={
                        **parser_metadata,
                        "page_name": page_name,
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

        if is_api_route:
            # Extract API route handler
            handler_match = re.search(r"export\s+default\s+function\s+(\w+)", content)
            if handler_match:
                handler_name = handler_match.group(1)
                start_pos = handler_match.start()
                end_pos = self._find_function_end(content, start_pos)

                handler_content = content[start_pos:end_pos]
                start_line = content[:start_pos].count("\n") + 1
                end_line = content[:end_pos].count("\n") + 1

                signature = f"api_route:{handler_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="nextjs_api_route",
                    content=handler_content,
                    metadata={
                        **parser_metadata,
                        "handler_name": handler_name,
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

        # Extract server actions
        for match in self.server_action_pattern.finditer(content):
            start_pos = match.start()
            func_match = self._find_function_after_use_server(content, start_pos)
            if func_match:
                func_name = func_match.group(1)
                func_start = func_match.start()
                func_end = self._find_function_end(content, func_start)

                action_content = content[func_start:func_end]
                start_line = content[:func_start].count("\n") + 1
                end_line = content[:func_end].count("\n") + 1

                signature = f"server_action:{func_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="nextjs_server_action",
                    content=action_content,
                    metadata={
                        **parser_metadata,
                        "action_name": func_name,
                        "signature": signature,
                        "signature_quality": signature_quality,
                        "start_line": start_line,
                        "end_line": end_line,
                        "start_byte": func_start,
                        "end_byte": func_end,
                        "extractor_version": self.get_extractor_version(),
                    },
                )
                yield artifact

    def _find_function_after_use_server(self, content: str, use_server_pos: int) -> re.Match | None:
        """Find function definition after 'use server'."""
        remaining = content[use_server_pos:]
        func_match = re.search(r"^\s*export\s+(?:async\s+)?function\s+(\w+)", remaining, re.MULTILINE)
        return func_match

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
        return ["nextjs_page", "nextjs_api_route", "nextjs_server_action"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains Next.js code."""
        if not file_path.endswith((".ts", ".tsx", ".js", ".jsx")):
            return False

        return (
            "next" in content.lower()
            or "getServerSideProps" in content
            or "use server" in content
            or "/api/" in file_path
            or "page.tsx" in file_path
        )

