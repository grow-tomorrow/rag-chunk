"""Jupyter notebook extractor."""

import json
import re
from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class JupyterExtractor(ASTArtifactExtractor):
    """Extract Jupyter notebook cells, functions, and classes."""

    def __init__(self):
        """Initialize Jupyter extractor."""
        # Pattern for Python functions
        self.function_pattern = re.compile(
            r"^\s*def\s+(\w+)\s*\(",
            re.MULTILINE,
        )
        # Pattern for Python classes
        self.class_pattern = re.compile(
            r"^\s*class\s+(\w+)",
            re.MULTILINE,
        )
        # Pattern for magic commands
        self.magic_pattern = re.compile(
            r"^%{1,2}(\w+)",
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
        Extract Jupyter notebook artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content (JSON string)
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for cells, functions, classes, and magic commands
        """
        try:
            notebook = json.loads(content)
        except json.JSONDecodeError:
            return

        cells = notebook.get("cells", [])
        cell_index = 0

        for cell in cells:
            cell_type = cell.get("cell_type", "unknown")
            cell_source = "".join(cell.get("source", []))

            if cell_type == "code":
                # Extract code cell
                start_line = sum(len(cells[i].get("source", [])) for i in range(cell_index)) + 1
                end_line = start_line + len(cell.get("source", [])) - 1

                signature = f"code_cell:{cell_index}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="notebook_code_cell",
                    content=cell_source,
                    metadata={
                        **parser_metadata,
                        "cell_index": cell_index,
                        "cell_type": cell_type,
                        "signature": signature,
                        "signature_quality": signature_quality,
                        "start_line": start_line,
                        "end_line": end_line,
                        "start_byte": 0,  # Approximate
                        "end_byte": len(cell_source),
                        "extractor_version": self.get_extractor_version(),
                    },
                )
                yield artifact

                # Extract functions from code cell
                for func_match in self.function_pattern.finditer(cell_source):
                    func_name = func_match.group(1)
                    func_start = func_match.start()
                    func_end = self._find_function_end(cell_source, func_start)

                    func_content = cell_source[func_start:func_end]
                    func_signature = f"function:{func_name}"

                    func_artifact = Artifact(
                        artifact_id="",
                        source_ref=source_ref,
                        artifact_path=file_path,
                        artifact_type="notebook_function",
                        content=func_content,
                        metadata={
                            **parser_metadata,
                            "function_name": func_name,
                            "cell_index": cell_index,
                            "signature": func_signature,
                            "signature_quality": "strong",
                            "start_line": start_line + cell_source[:func_start].count("\n"),
                            "end_line": start_line + cell_source[:func_end].count("\n"),
                            "start_byte": func_start,
                            "end_byte": func_end,
                            "extractor_version": self.get_extractor_version(),
                        },
                    )
                    yield func_artifact

                # Extract classes from code cell
                for class_match in self.class_pattern.finditer(cell_source):
                    class_name = class_match.group(1)
                    class_start = class_match.start()
                    class_end = self._find_class_end(cell_source, class_start)

                    class_content = cell_source[class_start:class_end]
                    class_signature = f"class:{class_name}"

                    class_artifact = Artifact(
                        artifact_id="",
                        source_ref=source_ref,
                        artifact_path=file_path,
                        artifact_type="notebook_class",
                        content=class_content,
                        metadata={
                            **parser_metadata,
                            "class_name": class_name,
                            "cell_index": cell_index,
                            "signature": class_signature,
                            "signature_quality": "strong",
                            "start_line": start_line + cell_source[:class_start].count("\n"),
                            "end_line": start_line + cell_source[:class_end].count("\n"),
                            "start_byte": class_start,
                            "end_byte": class_end,
                            "extractor_version": self.get_extractor_version(),
                        },
                    )
                    yield class_artifact

                # Extract magic commands
                for magic_match in self.magic_pattern.finditer(cell_source):
                    magic_name = magic_match.group(1)
                    magic_start = magic_match.start()
                    magic_end = cell_source.find("\n", magic_start)
                    if magic_end == -1:
                        magic_end = len(cell_source)

                    magic_content = cell_source[magic_start:magic_end]
                    magic_signature = f"magic:{magic_name}"

                    magic_artifact = Artifact(
                        artifact_id="",
                        source_ref=source_ref,
                        artifact_path=file_path,
                        artifact_type="notebook_magic",
                        content=magic_content,
                        metadata={
                            **parser_metadata,
                            "magic_name": magic_name,
                            "cell_index": cell_index,
                            "signature": magic_signature,
                            "signature_quality": "strong",
                            "start_line": start_line + cell_source[:magic_start].count("\n"),
                            "end_line": start_line + cell_source[:magic_end].count("\n"),
                            "start_byte": magic_start,
                            "end_byte": magic_end,
                            "extractor_version": self.get_extractor_version(),
                        },
                    )
                    yield magic_artifact

            elif cell_type == "markdown":
                # Extract markdown cell
                start_line = sum(len(cells[i].get("source", [])) for i in range(cell_index)) + 1
                end_line = start_line + len(cell.get("source", [])) - 1

                signature = f"markdown_cell:{cell_index}"
                signature_quality = "strong"

                artifact = Artifact(
                    artifact_id="",
                    source_ref=source_ref,
                    artifact_path=file_path,
                    artifact_type="notebook_markdown_cell",
                    content=cell_source,
                    metadata={
                        **parser_metadata,
                        "cell_index": cell_index,
                        "cell_type": cell_type,
                        "signature": signature,
                        "signature_quality": signature_quality,
                        "start_line": start_line,
                        "end_line": end_line,
                        "start_byte": 0,
                        "end_byte": len(cell_source),
                        "extractor_version": self.get_extractor_version(),
                    },
                )
                yield artifact

            cell_index += 1

    def _find_function_end(self, content: str, start_pos: int) -> int:
        """Find end of function definition."""
        pos = start_pos
        in_string = False
        string_char = None

        # Find function definition line
        while pos < len(content) and content[pos] != "\n":
            pos += 1

        # Get base indent
        line_start = pos
        while line_start > 0 and content[line_start - 1] != "\n":
            line_start -= 1
        base_indent = len(content[line_start:pos]) - len(content[line_start:pos].lstrip())

        pos += 1  # Move past newline

        while pos < len(content):
            char = content[pos]

            if char in ('"', "'", "`") and (pos == 0 or content[pos - 1] != "\\"):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None

            if not in_string and char == "\n":
                # Check if next line is at same or less indent (end of function)
                next_line_start = pos + 1
                if next_line_start >= len(content):
                    return len(content)

                next_line_end = next_line_start
                while next_line_end < len(content) and content[next_line_end] != "\n":
                    next_line_end += 1

                next_line = content[next_line_start:next_line_end]
                next_indent = len(next_line) - len(next_line.lstrip())

                if next_line.strip() and next_indent <= base_indent:
                    return pos + 1

            pos += 1

        return len(content)

    def _find_class_end(self, content: str, start_pos: int) -> int:
        """Find end of class definition."""
        pos = start_pos
        in_string = False
        string_char = None

        # Find class definition line
        while pos < len(content) and content[pos] != "\n":
            pos += 1

        # Get base indent
        line_start = pos
        while line_start > 0 and content[line_start - 1] != "\n":
            line_start -= 1
        base_indent = len(content[line_start:pos]) - len(content[line_start:pos].lstrip())

        pos += 1  # Move past newline

        while pos < len(content):
            char = content[pos]

            if char in ('"', "'", "`") and (pos == 0 or content[pos - 1] != "\\"):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None

            if not in_string and char == "\n":
                # Check if next line is at same or less indent (end of class)
                next_line_start = pos + 1
                if next_line_start >= len(content):
                    return len(content)

                next_line_end = next_line_start
                while next_line_end < len(content) and content[next_line_end] != "\n":
                    next_line_end += 1

                next_line = content[next_line_start:next_line_end]
                next_indent = len(next_line) - len(next_line.lstrip())

                if next_line.strip() and next_indent <= base_indent:
                    return pos + 1

            pos += 1

        return len(content)

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return [
            "notebook_code_cell",
            "notebook_markdown_cell",
            "notebook_function",
            "notebook_class",
            "notebook_magic",
        ]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file is a Jupyter notebook."""
        if not file_path.endswith(".ipynb"):
            return False

        try:
            notebook = json.loads(content)
            return "cells" in notebook and "metadata" in notebook
        except (json.JSONDecodeError, TypeError):
            return False

