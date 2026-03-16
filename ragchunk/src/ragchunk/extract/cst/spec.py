"""Spec-driven extractor definitions.

COMPATIBILITY SHIM: This module re-exports from the plan-aligned location.
New code should import from ragchunk.extractors.cst.spec and ragchunk.extractors.cst.spec_runner instead.
"""

# Re-export from plan-aligned location
from ragchunk.extractors.cst.spec import ExtractorSpec, MatcherSpec
from ragchunk.extractors.cst.spec_runner import SpecRunner

__all__ = ["ExtractorSpec", "MatcherSpec", "SpecRunner"]
