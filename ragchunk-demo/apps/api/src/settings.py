"""Environment-driven settings for the demo API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List
from urllib.parse import urlparse


def _parse_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv(name: str, default: Iterable[str]) -> List[str]:
    value = os.getenv(name)
    if value is None:
        return list(default)
    return [item.strip() for item in value.split(",") if item.strip()]


DEMO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = Path(os.getenv("RAGCHUNK_DATA_DIR", DEMO_ROOT / "data")).resolve()
JOBS_DIR = DATA_DIR / "jobs"
RECORDS_DIR = DATA_DIR / "records"
EVAL_DIR = DATA_DIR / "eval"
EVAL_RESULTS_DIR = EVAL_DIR / "results"

for directory in (DATA_DIR, JOBS_DIR, RECORDS_DIR, EVAL_DIR, EVAL_RESULTS_DIR):
    directory.mkdir(parents=True, exist_ok=True)

FIXTURES_DIR = Path(
    os.getenv("RAGCHUNK_FIXTURES_DIR", DEMO_ROOT / "tests" / "fixtures")
).resolve()

DEPLOYMENT_MODE = os.getenv("RAGCHUNK_DEPLOYMENT_MODE", "local").strip().lower()
HOSTED_MODE = DEPLOYMENT_MODE in {"hosted", "public", "production"}

DEFAULT_CORS_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
CORS_ORIGINS = _parse_csv("RAGCHUNK_CORS_ORIGINS", DEFAULT_CORS_ORIGINS)

DEFAULT_ALLOWED_SOURCE_TYPES = ["git", "url", "local"] if not HOSTED_MODE else ["git"]
ALLOWED_SOURCE_TYPES = _parse_csv("RAGCHUNK_ALLOWED_SOURCE_TYPES", DEFAULT_ALLOWED_SOURCE_TYPES)
if HOSTED_MODE:
    ALLOWED_SOURCE_TYPES = [source_type for source_type in ALLOWED_SOURCE_TYPES if source_type != "local"]
ALLOWED_GIT_HOSTS = _parse_csv("RAGCHUNK_ALLOWED_GIT_HOSTS", ["github.com"] if HOSTED_MODE else [])
ALLOWED_URL_HOSTS = _parse_csv(
    "RAGCHUNK_ALLOWED_URL_HOSTS",
    ["docs.python.org"] if HOSTED_MODE else [],
)

ENABLE_LOCAL_FIXTURES = _parse_bool(
    "RAGCHUNK_ENABLE_LOCAL_FIXTURES",
    default=(not HOSTED_MODE and "local" in ALLOWED_SOURCE_TYPES and FIXTURES_DIR.exists()),
)
HTTP_TIMEOUT_SECONDS = float(os.getenv("RAGCHUNK_HTTP_TIMEOUT_SECONDS", "30"))
MAX_DOWNLOAD_BYTES = int(os.getenv("RAGCHUNK_MAX_DOWNLOAD_BYTES", str(2 * 1024 * 1024)))
GIT_CLONE_DEPTH = int(os.getenv("RAGCHUNK_GIT_CLONE_DEPTH", "1"))


def is_source_type_allowed(source_type: str) -> bool:
    """Return True when a source type is allowed in the current deployment mode."""
    return source_type in ALLOWED_SOURCE_TYPES


def is_allowed_host(url: str, allowed_hosts: list[str]) -> bool:
    """Return True when the URL host is allowed, or unrestricted if no allowlist is set."""
    if not allowed_hosts:
        return True

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return any(host == allowed or host.endswith(f".{allowed}") for allowed in allowed_hosts)
