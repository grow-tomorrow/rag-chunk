"""Evaluation models."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class EvalQuery(BaseModel):
    """Evaluation query with expectations."""

    text: str
    expect: Dict[str, Any]


class EvalDataset(BaseModel):
    """Evaluation dataset."""

    collection: str
    queries: List[EvalQuery]


class EvalRequest(BaseModel):
    """Evaluation run request."""

    preset: str
    top_k: int = 5


class EvalResult(BaseModel):
    """Result for a single query."""

    query: str
    hit: bool
    rank: Optional[int] = None
    score: Optional[float] = None
    miss_reason: Optional[str] = None
    result_artifact_type: Optional[str] = None
    result_file: Optional[str] = None
    result_signature: Optional[str] = None


class EvalReport(BaseModel):
    """Evaluation report."""

    preset: str
    collection: str
    top_k: int
    total_queries: int
    hit_rate: float
    mrr: float
    miss_buckets: Dict[str, int]
    results: List[EvalResult]
