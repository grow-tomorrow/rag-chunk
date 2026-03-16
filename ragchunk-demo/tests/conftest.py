"""Pytest configuration."""

import os
import shutil
import tempfile
from pathlib import Path

import pytest

TEST_DATA_DIR = Path(tempfile.mkdtemp(prefix="ragchunk-demo-tests-"))

os.environ.setdefault("RAGCHUNK_DATA_DIR", str(TEST_DATA_DIR))
os.environ.setdefault("VECTOR_DB_TYPE", "memory")
os.environ.setdefault("RAGCHUNK_DEPLOYMENT_MODE", "hosted")
os.environ.setdefault("RAGCHUNK_ALLOWED_SOURCE_TYPES", "git,url")
os.environ.setdefault("RAGCHUNK_ALLOWED_GIT_HOSTS", "github.com")
os.environ.setdefault("RAGCHUNK_ALLOWED_URL_HOSTS", "docs.python.org")
os.environ.setdefault("RAGCHUNK_ENABLE_LOCAL_FIXTURES", "false")


@pytest.fixture
def test_data_dir(tmp_path):
    """Create temporary data directory."""
    return tmp_path / "data"


@pytest.fixture(autouse=True)
def reset_demo_state():
    """Reset filesystem and in-memory DB state between tests."""
    if TEST_DATA_DIR.exists():
        shutil.rmtree(TEST_DATA_DIR)
    TEST_DATA_DIR.mkdir(parents=True, exist_ok=True)

    from src.settings import EVAL_DIR, EVAL_RESULTS_DIR, JOBS_DIR, RECORDS_DIR

    for directory in (JOBS_DIR, RECORDS_DIR, EVAL_DIR, EVAL_RESULTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    from src.db.memory_adapter import MemoryAdapter

    MemoryAdapter._collections = {}
    yield

