"""Source handling service."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

import git
import httpx

from src.settings import (
    ALLOWED_GIT_HOSTS,
    ALLOWED_SOURCE_TYPES,
    ALLOWED_URL_HOSTS,
    ENABLE_LOCAL_FIXTURES,
    FIXTURES_DIR,
    GIT_CLONE_DEPTH,
    HOSTED_MODE,
    HTTP_TIMEOUT_SECONDS,
    MAX_DOWNLOAD_BYTES,
    is_allowed_host,
    is_source_type_allowed,
)


class SourceService:
    """Handles source retrieval (git clone, URL download)."""

    @staticmethod
    def validate_source_request(source_type: str, source_location: str) -> None:
        """Validate a source request against deployment-mode restrictions."""
        if not is_source_type_allowed(source_type):
            allowed = ", ".join(ALLOWED_SOURCE_TYPES)
            raise PermissionError(
                f"Source type '{source_type}' is not allowed in this deployment. Allowed types: {allowed}."
            )

        if source_type == "local":
            if HOSTED_MODE:
                raise PermissionError("Local path ingest is disabled in hosted mode.")
            source_path = Path(source_location).expanduser().resolve()
            if not source_path.exists():
                raise ValueError(f"Local source path does not exist: {source_location}")
            return

        parsed = urlparse(source_location)
        if not parsed.scheme or not parsed.hostname:
            raise ValueError(f"Invalid source location: {source_location}")

        if source_type == "git":
            if HOSTED_MODE and parsed.scheme != "https":
                raise PermissionError("Hosted mode only allows HTTPS git repositories.")
            if not is_allowed_host(source_location, ALLOWED_GIT_HOSTS):
                raise PermissionError(f"Git host '{parsed.hostname}' is not allowed.")
            return

        if source_type == "url":
            if HOSTED_MODE and parsed.scheme != "https":
                raise PermissionError("Hosted mode only allows HTTPS URL sources.")
            if not is_allowed_host(source_location, ALLOWED_URL_HOSTS):
                raise PermissionError(f"URL host '{parsed.hostname}' is not allowed.")
            return

        raise ValueError(f"Unknown source type: {source_type}")

    @staticmethod
    def _download_url(source_location: str, file_path: Path) -> None:
        """Download a URL source with timeout and size limits."""
        total_bytes = 0
        with httpx.stream(
            "GET",
            source_location,
            follow_redirects=True,
            timeout=HTTP_TIMEOUT_SECONDS,
        ) as response:
            response.raise_for_status()
            with open(file_path, "wb") as f:
                for chunk in response.iter_bytes():
                    total_bytes += len(chunk)
                    if total_bytes > MAX_DOWNLOAD_BYTES:
                        raise ValueError(
                            f"Downloaded content exceeds limit of {MAX_DOWNLOAD_BYTES} bytes."
                        )
                    f.write(chunk)

    @staticmethod
    def prepare_source(source_type: str, source_location: str) -> tuple[Path, Callable[[], None]]:
        """
        Prepare source for processing.

        Args:
            source_type: Type of source ('git', 'url', or 'local')
            source_location: Location of source (repo URL, file URL, or local path)

        Returns:
            Tuple of (source_path, cleanup_function)
        """
        SourceService.validate_source_request(source_type, source_location)

        if source_type == "local":
            source_path = Path(source_location).expanduser().resolve()
            return source_path, lambda: None

        temp_dir = Path(tempfile.mkdtemp(prefix="ragchunk-source-"))

        if source_type == "git":
            repo_path = temp_dir / "repo"
            git.Repo.clone_from(
                source_location,
                repo_path,
                depth=GIT_CLONE_DEPTH,
                multi_options=["--single-branch"],
                env={"GIT_TERMINAL_PROMPT": "0"},
            )
            return repo_path, lambda: shutil.rmtree(temp_dir, ignore_errors=True)

        if source_type == "url":
            parsed = urlparse(source_location)
            suffix = Path(parsed.path).suffix or ".txt"
            file_path = temp_dir / f"source{suffix}"
            SourceService._download_url(source_location, file_path)
            return file_path, lambda: shutil.rmtree(temp_dir, ignore_errors=True)

        raise ValueError(f"Unknown source type: {source_type}")

    @staticmethod
    def get_capabilities() -> dict:
        """Return ingest capabilities for UI and API consumers."""
        return {
            "deployment_mode": "hosted" if HOSTED_MODE else "local",
            "hosted_mode": HOSTED_MODE,
            "allowed_source_types": ALLOWED_SOURCE_TYPES,
            "local_fixture_presets_enabled": ENABLE_LOCAL_FIXTURES,
            "allowed_git_hosts": ALLOWED_GIT_HOSTS,
            "allowed_url_hosts": ALLOWED_URL_HOSTS,
        }

    @staticmethod
    def get_preset_sources() -> list[dict]:
        """Get preset sources allowed in the current deployment mode."""
        presets = [
            {
                "id": "fastapi",
                "name": "FastAPI",
                "type": "git",
                "location": "https://github.com/tiangolo/fastapi.git",
                "description": "FastAPI web framework",
                "auto_index": True,
            },
            {
                "id": "pydantic",
                "name": "Pydantic",
                "type": "git",
                "location": "https://github.com/pydantic/pydantic.git",
                "description": "Data validation library",
                "auto_index": True,
            },
            {
                "id": "python-docs",
                "name": "Python Docs",
                "type": "url",
                "location": "https://docs.python.org/3/",
                "description": "Python documentation",
                "auto_index": True,
            },
        ]

        if ENABLE_LOCAL_FIXTURES:
            presets.extend(
                [
                    {
                        "id": "pathological-python",
                        "name": "Pathological Python (CST Test)",
                        "type": "local",
                        "location": str(FIXTURES_DIR / "python"),
                        "description": "Python fixture with stacked decorators, async, triple quotes",
                        "auto_index": True,
                        "local_only": True,
                    },
                    {
                        "id": "pathological-typescript",
                        "name": "Pathological TypeScript (CST Test)",
                        "type": "local",
                        "location": str(FIXTURES_DIR / "typescript"),
                        "description": "TypeScript fixture with braces in comments, template strings",
                        "auto_index": True,
                        "local_only": True,
                    },
                    {
                        "id": "pathological-vue",
                        "name": "Pathological Vue (CST Test)",
                        "type": "local",
                        "location": str(FIXTURES_DIR / "vue"),
                        "description": "Vue SFC fixture with mixed script blocks",
                        "auto_index": True,
                        "local_only": True,
                    },
                ]
            )

        allowed_presets = []
        for preset in presets:
            try:
                SourceService.validate_source_request(preset["type"], preset["location"])
            except (PermissionError, ValueError):
                continue
            allowed_presets.append(preset)

        return allowed_presets

