"""Tests for embedding providers."""

import pytest

from ragchunk.embed.noop_provider import NoopEmbeddingProvider
from ragchunk.embed.st_provider import SentenceTransformersProvider


def test_noop_provider_deterministic():
    """Noop provider produces deterministic embeddings."""
    provider = NoopEmbeddingProvider(dimension=10)

    texts = ["Hello", "World"]
    emb1 = provider.embed_texts(texts)
    emb2 = provider.embed_texts(texts)

    assert emb1 == emb2
    assert len(emb1) == 2
    assert len(emb1[0]) == 10


def test_noop_provider_model_id():
    """Noop provider has model ID."""
    provider = NoopEmbeddingProvider(dimension=384)
    assert provider.model_id() == "noop-384"


def test_noop_provider_different_texts():
    """Different texts produce different embeddings."""
    provider = NoopEmbeddingProvider(dimension=10)

    emb1 = provider.embed_texts(["Text 1"])
    emb2 = provider.embed_texts(["Text 2"])

    assert emb1 != emb2


def test_st_provider_requires_import():
    """ST provider requires sentence-transformers."""
    # This test will pass if import fails (expected in test env without embed deps)
    try:
        provider = SentenceTransformersProvider(model_name="all-MiniLM-L6-v2")
        # If we get here, test that it works
        texts = ["Hello", "World"]
        embeddings = provider.embed_texts(texts)
        assert len(embeddings) == 2
        assert len(embeddings[0]) > 0
        assert provider.model_id().startswith("sentence-transformers:")
    except ImportError:
        # Expected if sentence-transformers not installed
        pytest.skip("sentence-transformers not installed")

