"""Vector DB factory."""

import os
from typing import Optional

from src.db.base import VectorDB
from src.db.memory_adapter import MemoryAdapter
from src.db.qdrant_adapter import QdrantAdapter


def get_vector_db(db_type: Optional[str] = None) -> VectorDB:
    """
    Get vector database instance.

    Args:
        db_type: Database type ('qdrant', 'memory', 'milvus', 'chroma') or None for auto-detect

    Returns:
        VectorDB instance
    """
    db_type = db_type or os.getenv("VECTOR_DB_TYPE", "qdrant")

    if db_type == "qdrant":
        return QdrantAdapter()
    elif db_type == "memory":
        return MemoryAdapter()
    elif db_type == "milvus":
        # TODO: Implement MilvusAdapter
        raise NotImplementedError("Milvus adapter not yet implemented")
    elif db_type == "chroma":
        # TODO: Implement ChromaAdapter
        raise NotImplementedError("Chroma adapter not yet implemented")
    else:
        raise ValueError(f"Unknown vector DB type: {db_type}")

