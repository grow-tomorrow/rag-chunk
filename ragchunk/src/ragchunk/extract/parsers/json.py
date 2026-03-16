"""JSON parser."""

import json
from typing import Any, Dict


def parse_json(content: str) -> Dict[str, Any]:
    """
    Parse JSON content.

    Args:
        content: Raw JSON content

    Returns:
        Parsed JSON as dict

    Raises:
        json.JSONDecodeError: If content is not valid JSON
    """
    return json.loads(content)


def is_valid_json(content: str) -> bool:
    """
    Check if content is valid JSON.

    Args:
        content: Content to check

    Returns:
        True if valid JSON
    """
    try:
        json.loads(content)
        return True
    except (json.JSONDecodeError, ValueError):
        return False

