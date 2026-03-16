"""Deterministic hashing for IDs."""

import hashlib
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Union

if TYPE_CHECKING:
    from ragchunk.core.types import SourceRef


def stable_hash(*parts: Any) -> str:
    """
    Generate a stable hash from multiple parts.

    Args:
        *parts: Variable arguments to hash (will be converted to strings)

    Returns:
        Hexadecimal hash string
    """
    combined = "|".join(str(part) for part in parts)
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()


def artifact_id(
    source_ref: Union["SourceRef", Dict[str, Any]],
    artifact_path: str,
    artifact_type: str,
    normalizer_version: str = "1.0.0",
) -> str:
    """
    Generate deterministic artifact ID.

    Args:
        source_ref: Source reference (SourceRef or dict)
        artifact_path: Path within source
        artifact_type: Type of artifact
        normalizer_version: Version of normalizer (bumps change IDs)

    Returns:
        Deterministic artifact ID
    """
    if isinstance(source_ref, dict):
        path = source_ref.get("path", "")
        version = source_ref.get("version") or ""
        logical_id = source_ref.get("logical_id") or ""
    else:
        path = source_ref.path
        version = source_ref.version or ""
        logical_id = source_ref.logical_id or ""
    source_str = f"{path}|{version}|{logical_id}"
    return stable_hash(source_str, artifact_path, artifact_type, normalizer_version)


def chunk_record_id(
    artifact_id: str,
    start_offset: int,
    end_offset: int,
    chunker_version: str = "1.0.0",
    normalizer_version: str = "1.0.0",
) -> str:
    """
    Generate deterministic chunk record ID.

    Args:
        artifact_id: Parent artifact ID
        start_offset: Start character offset
        end_offset: End character offset
        chunker_version: Version of chunker (bumps change IDs)
        normalizer_version: Version of normalizer (bumps change IDs)

    Returns:
        Deterministic chunk record ID
    """
    return stable_hash(artifact_id, start_offset, end_offset, chunker_version, normalizer_version)


def artifact_record_id(
    artifact_id: str,
    pooling_strategy_version: str = "1.0.0",
    embed_model_id: Optional[str] = None,
) -> str:
    """
    Generate deterministic artifact record ID.

    Args:
        artifact_id: Base artifact ID
        pooling_strategy_version: Version of pooling strategy (bumps change IDs)
        embed_model_id: Embedding model identifier (None if no embeddings)

    Returns:
        Deterministic artifact record ID
    """
    parts = [artifact_id, pooling_strategy_version]
    if embed_model_id:
        parts.append(embed_model_id)
    return stable_hash(*parts)


def cst_artifact_id(
    source_ref: Union["SourceRef", Dict[str, Any]],
    artifact_path: str,
    artifact_type: str,
    symbol_signature: Optional[str] = None,
    extractor_version: str = "1.0.0",
    normalizer_version: str = "1.0.0",
    fallback_offset: Optional[int] = None,
) -> str:
    """
    Generate deterministic artifact ID for CST-derived artifacts.

    Uses symbol signature for stability across formatting changes.
    Falls back to offset-based hashing for weak signatures.

    Hash inputs (changing any of these will change the ID):
    - source_ref: Source reference containing path, version, logical_id
    - artifact_path: File path within source
    - artifact_type: Type of artifact (e.g., 'express_route', 'component')
    - symbol_signature: Symbol signature (e.g., 'GET:/api/users:handler') if available
    - extractor_version: Version of extractor (bumps change IDs)
    - normalizer_version: Version of normalizer (bumps change IDs)
    - fallback_offset: Byte offset for fallback hashing (if signature is weak)

    Non-hash metadata (changing these will NOT change the ID):
    - match_reason, symbol_path, confidence, signature_quality, extra_metadata

    Args:
        source_ref: Source reference (SourceRef or dict)
        artifact_path: Path within source
        artifact_type: Type of artifact (e.g., 'express_route', 'component')
        symbol_signature: Symbol signature (e.g., 'GET:/api/users:handler')
        extractor_version: Version of extractor (bumps change IDs)
        normalizer_version: Version of normalizer (bumps change IDs)
        fallback_offset: Byte offset for fallback hashing (if signature is weak)

    Returns:
        Deterministic artifact ID
    """
    if isinstance(source_ref, dict):
        path = source_ref.get("path", "")
        version = source_ref.get("version") or ""
        logical_id = source_ref.get("logical_id") or ""
    else:
        path = source_ref.path
        version = source_ref.version or ""
        logical_id = source_ref.logical_id or ""
    source_str = f"{path}|{version}|{logical_id}"

    # Use signature if available, otherwise fallback to offset
    if symbol_signature:
        return stable_hash(
            source_str,
            artifact_path,
            artifact_type,
            symbol_signature,
            extractor_version,
            normalizer_version,
        )
    elif fallback_offset is not None:
        # Fallback to offset-based hashing for weak signatures
        return stable_hash(
            source_str,
            artifact_path,
            artifact_type,
            fallback_offset,
            extractor_version,
            normalizer_version,
        )
    else:
        # No signature or offset, use basic hash
        return stable_hash(
            source_str,
            artifact_path,
            artifact_type,
            extractor_version,
            normalizer_version,
        )


# Alias for backward compatibility
ast_artifact_id = cst_artifact_id

