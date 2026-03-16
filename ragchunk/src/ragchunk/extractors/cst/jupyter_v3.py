"""Jupyter v3: Spec-driven CST extractor."""

import json
import re
from typing import Iterator, Dict, Any, List

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.helpers import CSTExtractorHelper
from ragchunk.extractors.cst.block_slicer import BlockSlicer


class JupyterV3Extractor(CSTArtifactExtractor):
    """Jupyter v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - notebook_code_cell
    - notebook_markdown_cell
    - notebook_function
    """

    def __init__(self):
        """Initialize Jupyter v3 extractor."""
        self.helper = CSTExtractorHelper()
        self.slicer = BlockSlicer()
        self.function_pattern = re.compile(r"^\s*def\s+(\w+)\s*\(", re.MULTILINE)

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file is a Jupyter notebook."""
        if not file_path.endswith(".ipynb"):
            return False
        try:
            notebook = json.loads(content)
            return "cells" in notebook and "metadata" in notebook
        except (json.JSONDecodeError, TypeError):
            return False

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract Jupyter notebook artifacts."""
        try:
            notebook = json.loads(content)
        except json.JSONDecodeError:
            return

        cells = notebook.get("cells", [])
        for cell_index, cell in enumerate(cells):
            cell_type = cell.get("cell_type", "unknown")
            cell_source = "".join(cell.get("source", []))
            
            if cell_type == "code":
                # Calculate line numbers (approximate)
                start_line = sum(len(cells[i].get("source", [])) for i in range(cell_index)) + 1
                end_line = start_line + len(cell.get("source", [])) - 1
                signature = f"code_cell:{cell_index}"
                symbol_path = f"{file_path}::cell.{cell_index}" if file_path else None
                
                artifact = self.helper.create_artifact(
                    source_ref=source_ref,
                    file_path=file_path,
                    artifact_type="notebook_code_cell",
                    content=cell_source,
                    signature=signature,
                    confidence=0.95,
                    start_line=start_line,
                    end_line=end_line,
                    start_byte=0,
                    end_byte=len(cell_source),
                    parser_metadata=parser_metadata,
                    framework="jupyter",
                    language="jupyter",
                    extractor_name="jupyter_v3",
                    extractor_version="3.0.0",
                    match_reason=f"Code cell found at index {cell_index}",
                    symbol_path=symbol_path,
                    extra_metadata={"cell_index": cell_index, "cell_type": cell_type},
                )
                yield artifact

                # Extract functions from code cells
                for func_match in self.function_pattern.finditer(cell_source):
                    func_name = func_match.group(1)
                    func_start = func_match.start()
                    base_indent = self.slicer.line_indent(cell_source, self.slicer.find_line_start(cell_source, func_start))
                    func_end = self.slicer.python_find_block_end_by_indent(cell_source, func_start, base_indent)
                    func_content = cell_source[func_start:func_end]
                    func_signature = f"function:{func_name}"
                    func_symbol_path = f"{file_path}::cell.{cell_index}.{func_name}" if file_path else None
                    
                    artifact = self.helper.create_artifact(
                        source_ref=source_ref,
                        file_path=file_path,
                        artifact_type="notebook_function",
                        content=func_content,
                        signature=func_signature,
                        confidence=0.9,
                        start_line=start_line + cell_source[:func_start].count("\n"),
                        end_line=start_line + cell_source[:func_end].count("\n"),
                        start_byte=func_start,
                        end_byte=func_end,
                        parser_metadata=parser_metadata,
                        framework="jupyter",
                        language="python",
                        extractor_name="jupyter_v3",
                        extractor_version="3.0.0",
                        match_reason=f"Function {func_name} found in code cell {cell_index}",
                        symbol_path=func_symbol_path,
                        extra_metadata={"function_name": func_name, "cell_index": cell_index},
                    )
                    yield artifact

            elif cell_type == "markdown":
                start_line = sum(len(cells[i].get("source", [])) for i in range(cell_index)) + 1
                end_line = start_line + len(cell.get("source", [])) - 1
                signature = f"markdown_cell:{cell_index}"
                symbol_path = f"{file_path}::cell.{cell_index}" if file_path else None
                
                artifact = self.helper.create_artifact(
                    source_ref=source_ref,
                    file_path=file_path,
                    artifact_type="notebook_markdown_cell",
                    content=cell_source,
                    signature=signature,
                    confidence=0.95,
                    start_line=start_line,
                    end_line=end_line,
                    start_byte=0,
                    end_byte=len(cell_source),
                    parser_metadata=parser_metadata,
                    framework="jupyter",
                    language="jupyter",
                    extractor_name="jupyter_v3",
                    extractor_version="3.0.0",
                    match_reason=f"Markdown cell found at index {cell_index}",
                    symbol_path=symbol_path,
                    extra_metadata={"cell_index": cell_index, "cell_type": cell_type},
                )
                yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return ["notebook_code_cell", "notebook_markdown_cell", "notebook_function", "notebook_class", "notebook_magic"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "3.0.0"

