"""CST (Concrete Syntax Tree) extraction module.

COMPATIBILITY SHIM: This module re-exports from the plan-aligned location.
New code should import from ragchunk.extractors.cst instead.
"""

# Re-export from plan-aligned location for backward compatibility
from ragchunk.extractors.cst import (
    CSTArtifactExtractor,
    BlockSlicer,
    CSTExtractorHelper,
    ExtractorSpec,
    MatcherSpec,
    SpecRunner,
)

# Keep registry import from old location for now
from ragchunk.extract.cst.registry import cst_extractor_registry

__all__ = [
    "CSTArtifactExtractor",
    "BlockSlicer",
    "CSTExtractorHelper",
    "ExtractorSpec",
    "MatcherSpec",
    "SpecRunner",
    "cst_extractor_registry",
]

