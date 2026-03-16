"""Spec-driven extractor definitions."""

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class MatcherSpec:
    """Specification for a single artifact matcher."""
    
    artifact_type: str
    regex: str
    anchor_strategy: str  # 'python_decorator', 'python_class', 'python_def', 'brace_block', 'paren_block'
    signature_builder: Callable[[Dict], str]
    metadata_builder: Optional[Callable[[Dict], Dict]] = None
    confidence_builder: Optional[Callable[[Dict], float]] = None
    requires_framework_import: bool = False
    framework_indicators: List[str] = field(default_factory=list)


@dataclass
class ExtractorSpec:
    """Specification for a complete extractor."""
    
    name: str
    framework: str
    language: str
    version: str
    matchers: List[MatcherSpec]
    supports_path_patterns: List[str] = field(default_factory=list)
    supports_content_indicators: List[str] = field(default_factory=list)
    requires_imports: List[str] = field(default_factory=list)

