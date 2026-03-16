"""Tests for filesystem extractor."""

import tempfile
from pathlib import Path

import pytest

from ragchunk.core.config import IgnoreConfig
from ragchunk.core.types import SourceRef
from ragchunk.extract.filesystem import FilesystemExtractor


def test_extract_single_file():
    """Extract single file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("Hello, world!")

        source_ref = SourceRef(path=str(test_file))
        extractor = FilesystemExtractor()
        artifacts = list(extractor.extract(source_ref))

        assert len(artifacts) == 1
        assert artifacts[0].content == "Hello, world!"
        assert artifacts[0].artifact_type == "file"


def test_extract_directory():
    """Extract files from directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        (Path(tmpdir) / "file1.txt").write_text("Content 1")
        (Path(tmpdir) / "file2.txt").write_text("Content 2")
        (Path(tmpdir) / "subdir").mkdir()
        (Path(tmpdir) / "subdir" / "file3.txt").write_text("Content 3")

        source_ref = SourceRef(path=tmpdir)
        extractor = FilesystemExtractor()
        artifacts = list(extractor.extract(source_ref))

        assert len(artifacts) == 3
        paths = {a.artifact_path for a in artifacts}
        assert "file1.txt" in paths or any("file1.txt" in p for p in paths)
        assert "file2.txt" in paths or any("file2.txt" in p for p in paths)


def test_ignore_binary_extensions():
    """Binary files are ignored."""
    with tempfile.TemporaryDirectory() as tmpdir:
        (Path(tmpdir) / "text.txt").write_text("Text")
        (Path(tmpdir) / "binary.bin").write_bytes(b"\x00\x01\x02")

        source_ref = SourceRef(path=tmpdir)
        extractor = FilesystemExtractor()
        artifacts = list(extractor.extract(source_ref))

        assert len(artifacts) == 1
        assert artifacts[0].content == "Text"


def test_ignore_large_files():
    """Large files are ignored."""
    with tempfile.TemporaryDirectory() as tmpdir:
        (Path(tmpdir) / "small.txt").write_text("Small")
        (Path(tmpdir) / "large.txt").write_text("x" * (11 * 1024 * 1024))  # 11MB

        ignore_config = IgnoreConfig(max_bytes=10 * 1024 * 1024)
        source_ref = SourceRef(path=tmpdir)
        extractor = FilesystemExtractor(ignore_config=ignore_config)
        artifacts = list(extractor.extract(source_ref))

        assert len(artifacts) == 1
        assert artifacts[0].content == "Small"


def test_ignore_glob_patterns():
    """Glob patterns are respected."""
    with tempfile.TemporaryDirectory() as tmpdir:
        (Path(tmpdir) / "file.txt").write_text("Text")
        (Path(tmpdir) / "__pycache__").mkdir()
        (Path(tmpdir) / "__pycache__" / "cache.pyc").write_bytes(b"binary")

        source_ref = SourceRef(path=tmpdir)
        extractor = FilesystemExtractor()
        artifacts = list(extractor.extract(source_ref))

        # Should only get file.txt, not cache.pyc
        assert len(artifacts) == 1
        assert "file.txt" in artifacts[0].artifact_path or "file.txt" in str(artifacts[0].artifact_path)


def test_encoding_error_handling():
    """Encoding errors are handled deterministically."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create file with invalid UTF-8
        test_file = Path(tmpdir) / "bad.txt"
        test_file.write_bytes(b"\xff\xfe\x00\x01")

        source_ref = SourceRef(path=str(test_file))
        extractor = FilesystemExtractor()
        artifacts = list(extractor.extract(source_ref))

        # Should still extract with replacement characters
        assert len(artifacts) == 1
        assert artifacts[0].content is not None

