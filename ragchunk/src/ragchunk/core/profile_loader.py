"""Semantic profile loader."""

import json
from pathlib import Path
from typing import Optional

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore

from ragchunk.core.semantic_profile import SemanticProfile


def find_profile_file(repo_root: Path) -> Optional[Path]:
    """
    Find semantic profile file in repository.

    Looks for:
    1. .rag/semantic-profile.yaml
    2. ragchunk.yaml (if it contains semantic profile)

    Args:
        repo_root: Repository root path

    Returns:
        Path to profile file or None
    """
    # Check .rag/semantic-profile.yaml
    rag_profile = repo_root / ".rag" / "semantic-profile.yaml"
    if rag_profile.exists():
        return rag_profile

    # Check ragchunk.yaml
    ragchunk_config = repo_root / "ragchunk.yaml"
    if ragchunk_config.exists():
        # Check if it contains semantic profile
        try:
            with open(ragchunk_config, "r") as f:
                data = yaml.safe_load(f)
                if data and "semantic_profile" in data:
                    return ragchunk_config
        except Exception:
            pass

    return None


def load_profile(profile_path: Path) -> Optional[SemanticProfile]:
    """
    Load semantic profile from file.

    Args:
        profile_path: Path to profile file

    Returns:
        SemanticProfile instance or None
    """
    if not profile_path.exists():
        return None

    try:
        with open(profile_path, "r") as f:
            if profile_path.suffix == ".json":
                data = json.load(f)
            else:
                if yaml is None:
                    raise ImportError("PyYAML is required to load YAML profiles. Install with: pip install pyyaml")
                data = yaml.safe_load(f)

            # If profile is nested in ragchunk.yaml
            if "semantic_profile" in data:
                data = data["semantic_profile"]

            return SemanticProfile(**data)
    except Exception:
        return None


def load_profile_from_repo(repo_root: Path) -> Optional[SemanticProfile]:
    """
    Load semantic profile from repository.

    Args:
        repo_root: Repository root path

    Returns:
        SemanticProfile instance or None
    """
    profile_path = find_profile_file(repo_root)
    if profile_path:
        return load_profile(profile_path)
    return None

