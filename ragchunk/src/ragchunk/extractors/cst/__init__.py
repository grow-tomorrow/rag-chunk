"""CST (Concrete Syntax Tree) extraction module.

CST extraction uses regex + structural analysis (indentation, braces, decorators)
rather than true AST semantics. This is honest about what we're doing:
structural slicing with semantic labels.
"""

from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.block_slicer import BlockSlicer
from ragchunk.extractors.cst.helpers import CSTExtractorHelper
from ragchunk.extractors.cst.spec import ExtractorSpec, MatcherSpec
from ragchunk.extractors.cst.spec_runner import SpecRunner

__all__ = [
    "CSTArtifactExtractor",
    "BlockSlicer",
    "CSTExtractorHelper",
    "ExtractorSpec",
    "MatcherSpec",
    "SpecRunner",
]
