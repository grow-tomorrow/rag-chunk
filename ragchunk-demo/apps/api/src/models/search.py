"""Search models."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class SearchRequest(BaseModel):
    """Search request."""

    query: str
    top_k: int = 10
    filters: Optional[Dict[str, Any]] = None


class TextSearchRequest(BaseModel):
    """Text search request."""

    collection: Optional[str] = None
    query: str
    top_k: int = 10
    filters: Optional[Dict[str, Any]] = None


class SearchResult(BaseModel):
    """Search result."""

    record_id: str
    artifact_id: str
    kind: str
    text: Optional[str] = None
    score: float
    metadata: Dict[str, Any]
    # Explain fields
    artifact_type: Optional[str] = None
    signature: Optional[str] = None
    confidence: Optional[float] = None
    file_path: Optional[str] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    preview: Optional[str] = None
    source_ref: Optional[str] = None


class ExplainMetadata(BaseModel):
    """Explain metadata for search response."""

    embedding_model: str
    embedding_dim: int
    collection_name: str
    top_k: int
    total_candidates: Optional[int] = None
    filters_summary: Optional[Dict[str, Any]] = None


class SearchResponse(BaseModel):
    """Search response."""

    results: List[SearchResult]
    total: int
    explain: Optional[ExplainMetadata] = None

