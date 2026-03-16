"""Semantic profile configuration."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ArtifactDefinition(BaseModel):
    """Definition of an artifact type in semantic profile."""

    artifact_type: str = Field(..., description="Artifact type identifier")
    atomic: bool = Field(default=True, description="Whether artifact should be kept atomic")
    boost: Optional[float] = Field(None, description="Optional boost for pooling")
    file_patterns: Optional[List[str]] = Field(None, description="File patterns to match")


class SemanticProfile(BaseModel):
    """Semantic profile configuration."""

    repo_type: Optional[str] = Field(None, description="Repository type (api-ts, react, mixed)")
    artifacts: List[ArtifactDefinition] = Field(
        default_factory=list, description="Artifact definitions"
    )
    file_patterns: Optional[Dict[str, List[str]]] = Field(
        None, description="File patterns per artifact type"
    )
    atomicity_rules: Optional[Dict[str, bool]] = Field(
        None, description="Atomicity rules per artifact type"
    )
    pooling_defaults: Optional[Dict[str, float]] = Field(
        None, description="Default pooling weights per artifact type"
    )

    def get_artifact_config(self, artifact_type: str) -> Optional[ArtifactDefinition]:
        """
        Get configuration for an artifact type.

        Args:
            artifact_type: Artifact type

        Returns:
            Artifact definition or None
        """
        for artifact_def in self.artifacts:
            if artifact_def.artifact_type == artifact_type:
                return artifact_def
        return None

    def is_atomic(self, artifact_type: str, default: bool = True) -> bool:
        """
        Check if artifact type should be atomic.

        Args:
            artifact_type: Artifact type
            default: Default value if not specified

        Returns:
            True if atomic
        """
        if self.atomicity_rules and artifact_type in self.atomicity_rules:
            return self.atomicity_rules[artifact_type]
        artifact_def = self.get_artifact_config(artifact_type)
        if artifact_def:
            return artifact_def.atomic
        return default

    def get_boost(self, artifact_type: str) -> Optional[float]:
        """
        Get boost value for artifact type.

        Args:
            artifact_type: Artifact type

        Returns:
            Boost value or None
        """
        if self.pooling_defaults and artifact_type in self.pooling_defaults:
            return self.pooling_defaults[artifact_type]
        artifact_def = self.get_artifact_config(artifact_type)
        if artifact_def:
            return artifact_def.boost
        return None

