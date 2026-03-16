"""Configuration management."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class IgnoreConfig(BaseModel):
    """Configuration for file ignore rules."""

    extensions: List[str] = Field(default_factory=lambda: [".bin", ".exe", ".so", ".dylib", ".dll"])
    globs: List[str] = Field(default_factory=lambda: ["**/__pycache__/**", "**/.git/**"])
    max_bytes: int = Field(default=10 * 1024 * 1024, description="Max file size in bytes (10MB default)")


class ChunkerConfig(BaseModel):
    """Configuration for chunking."""

    token_budget: int = Field(default=512, description="Target tokens per chunk")
    overlap: int = Field(default=50, description="Overlap tokens between chunks")
    chunker_version: str = Field(default="1.0.0", description="Chunker version for ID determinism")
    preserve_markdown_fences: bool = Field(default=True, description="Keep code fences atomic")
    preserve_json_structure: bool = Field(default=True, description="Keep JSON blocks atomic")


class EmbedConfig(BaseModel):
    """Configuration for embeddings."""

    provider: str = Field(default="noop", description="Embedding provider: 'noop', 'sentence-transformers'")
    model_id: Optional[str] = Field(None, description="Model identifier (auto-selected if None)")
    batch_size: int = Field(default=32, description="Batch size for embedding")


class PoolingConfig(BaseModel):
    """Configuration for pooling."""

    strategy: str = Field(default="mean", description="Pooling strategy: 'mean', 'weighted'")
    strategy_version: str = Field(default="1.0.0", description="Pooling strategy version")
    weights: Optional[Dict[str, float]] = Field(None, description="Weights for weighted pooling")


class ASTConfig(BaseModel):
    """Configuration for AST extraction."""

    enabled: bool = Field(default=True, description="Enable AST extraction")
    fallback_mode: str = Field(
        default="disable",
        description="Fallback mode when tree-sitter unavailable: 'disable', 'regex', 'text_only'",
    )
    artifact_priority: str = Field(
        default="both",
        description="Artifact priority: 'both', 'ast_only', 'text_only'",
    )


class RagchunkConfig(BaseModel):
    """Main configuration for ragchunk."""

    ignore: IgnoreConfig = Field(default_factory=IgnoreConfig)
    chunker: ChunkerConfig = Field(default_factory=ChunkerConfig)
    embed: EmbedConfig = Field(default_factory=EmbedConfig)
    pooling: PoolingConfig = Field(default_factory=PoolingConfig)
    ast: ASTConfig = Field(default_factory=ASTConfig)
    normalizer_version: str = Field(default="1.0.0", description="Normalizer version for ID determinism")
    semantic_profile_path: Optional[str] = Field(
        None, description="Path to semantic profile file (auto-discovered if None)"
    )

