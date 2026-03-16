"""Spec v3 data model for CST extractors."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

# --- Core Types ---

@dataclass
class TransformV3:
    name: str
    args: Optional[Dict[str, Any]] = None

@dataclass
class TemplateSpecV3:
    template: str
    transforms: Optional[Dict[str, List[TransformV3]]] = None

@dataclass
class FieldSpecV3:
    source: str  # "capture", "const", "template", "derive"
    value: Any = None
    transforms: Optional[List[TransformV3]] = None
    required: Optional[bool] = None

@dataclass
class ConditionV3:
    any_of: Optional[List['ConditionV3']] = None
    all_of: Optional[List['ConditionV3']] = None
    field_exists: Optional[str] = None
    content_contains: Optional[str] = None
    path_contains: Optional[str] = None
    regex_match: Optional[str] = None

@dataclass
class ConfidenceRuleV3:
    when: ConditionV3
    delta: Optional[float] = None
    set_to: Optional[float] = None

@dataclass
class ConfidenceSpecV3:
    base: float
    rules: Optional[List[ConfidenceRuleV3]] = None
    clamp: Optional[Tuple[float, float]] = None

@dataclass
class AnchorStepV3:
    op: str
    args: Optional[Dict[str, Any]] = None

@dataclass
class AnchorSpecV3:
    language: str
    steps: List[AnchorStepV3]

@dataclass
class RegexPatternV3:
    regex: str
    flags: Optional[List[str]] = None
    captures: Optional[Dict[str, Union[int, str]]] = None

@dataclass
class MatcherSpecV3:
    id: str
    artifact_type: str
    patterns: List[RegexPatternV3]
    anchor: AnchorSpecV3
    fields: Dict[str, FieldSpecV3]
    signature: TemplateSpecV3
    symbol_path: Optional[TemplateSpecV3] = None
    confidence: Optional[ConfidenceSpecV3] = None
    negative_patterns: Optional[List[RegexPatternV3]] = None
    max_span_bytes: Optional[int] = None
    priority: Optional[int] = None

@dataclass
class DedupePolicyV3:
    key_fields: List[str]
    keep: str  # "highest_confidence", "first", "largest_span", "smallest_span"

@dataclass
class OverlapPolicyV3:
    mode: str  # "keep_all", "keep_best_by_priority_then_confidence", "drop_nested_lower_priority"
    prefer_larger_span: Optional[bool] = None

@dataclass
class SpecDefaultsV3:
    common_metadata: Optional[Dict[str, Any]] = None
    default_confidence: Optional[float] = None
    default_priority: Optional[int] = None

@dataclass
class ExtractorSpecV3:
    name: str
    framework: str
    language: str
    version: str
    matchers: List[MatcherSpecV3]
    description: Optional[str] = None
    
    # Gating
    file_globs_include: Optional[List[str]] = None
    file_globs_exclude: Optional[List[str]] = None
    path_substrings_any: Optional[List[str]] = None
    content_indicators_any: Optional[List[str]] = None
    content_indicators_all: Optional[List[str]] = None
    imports_any: Optional[List[str]] = None
    min_indicator_hits: Optional[int] = None
    supports_score_threshold: Optional[float] = None

    # Policies
    dedupe: Optional[DedupePolicyV3] = None
    overlap: Optional[OverlapPolicyV3] = None
    preprocess: Optional[Dict[str, Any]] = None
    
    # Defaults
    defaults: Optional[SpecDefaultsV3] = None

