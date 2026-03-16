"""ragchunk - Deterministic RAG ingestion and artifact pooling library."""

from ragchunk.core.config import RagchunkConfig
from ragchunk.core.types import Artifact, Chunk, Record, SourceRef

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "Artifact",
    "Chunk",
    "RagchunkConfig",
    "Record",
    "SourceRef",
]

