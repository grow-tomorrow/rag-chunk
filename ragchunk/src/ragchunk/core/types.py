"""Core data types for ragchunk."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SourceRef(BaseModel):
    """Identifies the origin of an artifact."""

    path: str = Field(..., description="File path or URL")
    version: Optional[str] = Field(None, description="Version/commit identifier")
    logical_id: Optional[str] = Field(None, description="Logical identifier within source")


class Artifact(BaseModel):
    """Semantic container for content (file, endpoint, etc.)."""

    artifact_id: str = Field(..., description="Deterministic artifact identifier")
    source_ref: SourceRef = Field(..., description="Source reference")
    artifact_path: str = Field(..., description="Path within source")
    artifact_type: str = Field(..., description="Type of artifact (file, endpoint, etc.)")
    content: str = Field(..., description="Artifact content")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class Chunk(BaseModel):
    """A span of artifact content with structural guards."""

    artifact_id: str = Field(..., description="Parent artifact ID")
    start_offset: int = Field(..., description="Start character offset in artifact")
    end_offset: int = Field(..., description="End character offset in artifact")
    text: str = Field(..., description="Chunk text content")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Chunk metadata")


class Record(BaseModel):
    """Output record (chunk or artifact level)."""

    kind: str = Field(..., description="Record kind: 'chunk' or 'artifact'")
    record_id: str = Field(..., description="Deterministic record identifier")
    artifact_id: str = Field(..., description="Artifact identifier")
    parent_artifact_id: Optional[str] = Field(None, description="Parent artifact ID if nested")
    modality: str = Field(default="text", description="Content modality: 'text', 'image', 'audio'")
    text: Optional[str] = Field(None, description="Text content (for chunk records)")
    embedding: Optional[List[float]] = Field(None, description="Embedding vector")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Record metadata")
    links: Optional[List[Dict[str, str]]] = Field(None, description="Graph edges/links")

