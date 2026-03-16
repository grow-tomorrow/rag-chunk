"""Shared block slicer for CST extraction.

COMPATIBILITY SHIM: This module re-exports from the plan-aligned location.
New code should import from ragchunk.extractors.cst.block_slicer instead.
"""

from ragchunk.extractors.cst.block_slicer import BlockSlicer

__all__ = ["BlockSlicer"]
