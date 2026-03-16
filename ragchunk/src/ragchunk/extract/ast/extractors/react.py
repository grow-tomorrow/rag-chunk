"""React component and hook extractor."""

import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class ReactExtractor(ASTArtifactExtractor):
    """Extract React components and hooks."""

    def __init__(self):
        """Initialize React extractor."""
        # Pattern for function components: export (default)? function ComponentName(props) or const ComponentName = ...
        self.component_pattern = re.compile(
            r"(?:export\s+(?:default\s+)?)?(?:function\s+(\w+)|const\s+(\w+)\s*=\s*(?:\([^)]*\)\s*=>|function))",
            re.MULTILINE,
        )
        # Pattern for hooks: export function useHookName or const useHookName = ...
        self.hook_pattern = re.compile(
            r"(?:export\s+)?(?:function\s+(use\w+)|const\s+(use\w+)\s*=\s*(?:\([^)]*\)\s*=>|function))",
            re.MULTILINE,
        )
        # Pattern for Next.js pages: export default function Page or export default function getServerSideProps
        self.page_pattern = re.compile(
            r"export\s+default\s+function\s+(\w+)|export\s+(?:async\s+)?function\s+(getServerSideProps|getStaticProps|getStaticPaths)",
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
        Extract React artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for components, hooks, and pages
        """
        # Extract components
        for match in self.component_pattern.finditer(content):
            component_name = match.group(1) or match.group(2)
            if component_name and component_name[0].isupper():
                start_pos = match.start()
                end_pos = self._find_function_end(content, start_pos)

                component_content = content[start_pos:end_pos]
                start_line = content[:start_pos].count("\n") + 1
                end_line = content[:end_pos].count("\n") + 1

                # Generate signature
                signature = self._generate_component_signature(component_name, component_content)
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="component",
                    content=component_content,
                    metadata={
                        **parser_metadata,
                        "component_name": component_name,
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

        # Extract hooks
        for match in self.hook_pattern.finditer(content):
            hook_name = match.group(1) or match.group(2)
            if hook_name:
                start_pos = match.start()
                end_pos = self._find_function_end(content, start_pos)

                hook_content = content[start_pos:end_pos]
                start_line = content[:start_pos].count("\n") + 1
                end_line = content[:end_pos].count("\n") + 1

                signature = f"hook:{hook_name}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="hook",
                    content=hook_content,
                    metadata={
                        **parser_metadata,
                        "hook_name": hook_name,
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

        # Extract Next.js pages
        if "page.tsx" in file_path or "page.js" in file_path or "page.ts" in file_path:
            for match in self.page_pattern.finditer(content):
                page_name = match.group(1) or match.group(2)
                if page_name:
                    start_pos = match.start()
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
                        artifact_type="page_module",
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

    def _find_function_end(self, content: str, start_pos: int) -> int:
        """Find end of function definition."""
        pos = start_pos
        brace_count = 0
        paren_count = 0
        in_string = False
        string_char = None
        found_opening_brace = False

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
                elif char == ")":
                    paren_count -= 1
                elif char == "{":
                    brace_count += 1
                    found_opening_brace = True
                elif char == "}":
                    brace_count -= 1
                    if found_opening_brace and brace_count == 0:
                        return pos + 1

            pos += 1

        return len(content)

    def _generate_component_signature(self, name: str, content: str) -> str:
        """Generate signature for component."""
        # Try to extract props type/interface
        props_match = re.search(r"(?:props|Props)\s*[:=]\s*\{([^}]*)\}", content)
        if props_match:
            props_str = props_match.group(1)
            # Count props (rough approximation)
            prop_count = len([p for p in props_str.split(",") if p.strip()])
            return f"component:{name}:props:{prop_count}"
        return f"component:{name}"

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["component", "hook", "page_module"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file contains React code."""
        # Check file extension
        if not file_path.endswith((".js", ".ts", ".jsx", ".tsx")):
            return False

        # Check for React imports or JSX
        return (
            "react" in content.lower()
            or "from 'react'" in content
            or "from \"react\"" in content
            or "<" in content
            and ">" in content  # Simple JSX check
        )

