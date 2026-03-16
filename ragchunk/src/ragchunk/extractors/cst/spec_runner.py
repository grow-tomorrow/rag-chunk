"""Spec runner for executing spec-driven extractors."""

import re
from typing import Dict, List, Optional

from ragchunk.extractors.cst.block_slicer import BlockSlicer
from ragchunk.extractors.cst.spec import ExtractorSpec, MatcherSpec


class SpecRunner:
    """Runs spec-driven extraction."""
    
    def __init__(self, spec: ExtractorSpec):
        self.spec = spec
        self.slicer = BlockSlicer()
    
    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file is supported based on spec."""
        # Check path patterns
        if self.spec.supports_path_patterns:
            if not any(pattern in file_path for pattern in self.spec.supports_path_patterns):
                return False
        
        # Check content indicators
        if self.spec.supports_content_indicators:
            if not any(indicator in content for indicator in self.spec.supports_content_indicators):
                return False
        
        # Check required imports
        if self.spec.requires_imports:
            if not any(imp in content for imp in self.spec.requires_imports):
                return False
        
        return True
    
    def extract_artifacts(self, content: str, file_path: str) -> List[Dict]:
        """Extract artifacts using spec matchers."""
        artifacts = []
        # Track seen spans to prevent duplicates: (artifact_type, start_byte, end_byte)
        seen_spans = set()
        
        for matcher in self.spec.matchers:
            # Find matches
            pattern = re.compile(matcher.regex, re.MULTILINE)
            for match in pattern.finditer(content):
                match_data = {
                    "match": match,
                    "content": content,
                    "file_path": file_path,
                    "matcher": matcher,
                }
                
                # Extract span using anchor strategy
                span = self._extract_span(match_data, matcher.anchor_strategy)
                if not span:
                    continue
                
                # Check for duplicates
                span_key = (matcher.artifact_type, span["start_byte"], span["end_byte"])
                if span_key in seen_spans:
                    continue
                seen_spans.add(span_key)
                
                # Build signature
                signature = matcher.signature_builder(match_data)
                
                # Build metadata
                metadata = matcher.metadata_builder(match_data) if matcher.metadata_builder else {}
                metadata.update({
                    "signature": signature,
                    "framework": self.spec.framework,
                    "language": self.spec.language,
                    "extractor": self.spec.name,
                    "extractor_version": self.spec.version,
                })
                
                # Build confidence
                confidence = matcher.confidence_builder(match_data) if matcher.confidence_builder else 0.8
                metadata["confidence"] = confidence
                
                # Determine signature quality
                if confidence >= 0.95:
                    signature_quality = "strong"
                elif confidence >= 0.8:
                    signature_quality = "medium"
                else:
                    signature_quality = "weak"
                metadata["signature_quality"] = signature_quality
                
                artifacts.append({
                    "artifact_type": matcher.artifact_type,
                    "content": span["content"],
                    "start_byte": span["start_byte"],
                    "end_byte": span["end_byte"],
                    "start_line": span["start_line"],
                    "end_line": span["end_line"],
                    "metadata": metadata,
                })
        
        return artifacts
    
    def _extract_span(self, match_data: Dict, strategy: str) -> Optional[Dict]:
        """Extract span using specified strategy."""
        match = match_data["match"]
        content = match_data["content"]
        start_pos = match.start()
        
        if strategy == "python_decorator":
            # Find decorator stack start
            decorator_start = self.slicer.python_find_decorator_stack_start(content, start_pos)
            # Find def/class after
            def_info = self.slicer.python_find_def_or_class_after(content, start_pos)
            if not def_info:
                return None
            def_start, def_type = def_info
            # Find block end
            base_indent = self.slicer.line_indent(content, self.slicer.find_line_start(content, def_start))
            def_end = self.slicer.python_find_block_end_by_indent(content, def_start, base_indent)
            
            return {
                "content": content[decorator_start:def_end],
                "start_byte": decorator_start,
                "end_byte": def_end,
                "start_line": content[:decorator_start].count("\n") + 1,
                "end_line": content[:def_end].count("\n") + 1,
            }
        
        elif strategy == "python_class":
            class_start = start_pos
            base_indent = self.slicer.line_indent(content, self.slicer.find_line_start(content, class_start))
            class_end = self.slicer.python_find_block_end_by_indent(content, class_start, base_indent)
            
            return {
                "content": content[class_start:class_end],
                "start_byte": class_start,
                "end_byte": class_end,
                "start_line": content[:class_start].count("\n") + 1,
                "end_line": content[:class_end].count("\n") + 1,
            }
        
        elif strategy == "python_def":
            def_start = start_pos
            base_indent = self.slicer.line_indent(content, self.slicer.find_line_start(content, def_start))
            def_end = self.slicer.python_find_block_end_by_indent(content, def_start, base_indent)
            
            return {
                "content": content[def_start:def_end],
                "start_byte": def_start,
                "end_byte": def_end,
                "start_line": content[:def_start].count("\n") + 1,
                "end_line": content[:def_end].count("\n") + 1,
            }
        
        elif strategy == "brace_block":
            block_start = start_pos
            block_end = self.slicer.brace_find_block_end(content, block_start)
            
            return {
                "content": content[block_start:block_end],
                "start_byte": block_start,
                "end_byte": block_end,
                "start_line": content[:block_start].count("\n") + 1,
                "end_line": content[:block_end].count("\n") + 1,
            }
        
        elif strategy == "paren_block":
            block_start = start_pos
            block_end = self.slicer.find_paren_block_end(content, block_start)
            
            return {
                "content": content[block_start:block_end],
                "start_byte": block_start,
                "end_byte": block_end,
                "start_line": content[:block_start].count("\n") + 1,
                "end_line": content[:block_end].count("\n") + 1,
            }
        
        elif strategy == "decorator_then_class":
            # Find class after decorator (for TypeScript/JavaScript decorators)
            decorator_pos = start_pos
            result = self.slicer.find_exported_class_after_decorator(content, decorator_pos)
            if not result:
                return None
            class_start, class_end = result
            
            return {
                "content": content[class_start:class_end],
                "start_byte": class_start,
                "end_byte": class_end,
                "start_line": content[:class_start].count("\n") + 1,
                "end_line": content[:class_end].count("\n") + 1,
            }
        
        return None

