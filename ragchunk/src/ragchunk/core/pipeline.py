"""Pipeline orchestration."""

from typing import Iterator, List

from ragchunk.core.types import Artifact, Chunk, Record


def artifacts_to_chunks(artifacts: List[Artifact], chunker) -> Iterator[Chunk]:
    """
    Convert artifacts to chunks using a chunker.

    Args:
        artifacts: List of artifacts
        chunker: Chunker instance with chunk() method

    Yields:
        Chunk objects
    """
    for artifact in artifacts:
        for chunk in chunker.chunk(artifact):
            yield chunk


def chunks_to_records(chunks, config) -> Iterator[Record]:
    """
    Convert chunks to chunk records.

    Args:
        chunks: Iterable of chunks
        config: Configuration object

    Yields:
        Record objects (kind='chunk')
    """
    from ragchunk.core.hashing import chunk_record_id

    for chunk in chunks:
        record_id = chunk_record_id(
            chunk.artifact_id,
            chunk.start_offset,
            chunk.end_offset,
            config.chunker.chunker_version,
            config.normalizer_version,
        )
        yield Record(
            kind="chunk",
            record_id=record_id,
            artifact_id=chunk.artifact_id,
            modality="text",
            text=chunk.text,
            metadata=chunk.metadata,
        )

