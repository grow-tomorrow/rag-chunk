"""Base CST artifact extractor interface.

COMPATIBILITY SHIM: This module re-exports from the plan-aligned location.
New code should import from ragchunk.extractors.cst.base instead.
"""

from ragchunk.extractors.cst.base import CSTArtifactExtractor

__all__ = ["CSTArtifactExtractor"]
