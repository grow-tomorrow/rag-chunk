"""AST extractors for specific patterns."""

# Import extractors to trigger registration
from ragchunk.extract.ast.extractors.express import ExpressRouteExtractor
from ragchunk.extract.ast.extractors.react import ReactExtractor
from ragchunk.extract.ast.extractors.schema import SchemaExtractor

__all__ = ["ExpressRouteExtractor", "ReactExtractor", "SchemaExtractor"]

