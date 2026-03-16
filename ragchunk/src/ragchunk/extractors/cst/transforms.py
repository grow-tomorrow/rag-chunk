"""Standard library of transforms for Spec v3."""

import re
import hashlib
from typing import Any, Dict

def _slugify(value: str) -> str:
    """Convert to a safe identifier."""
    # Simple slugify: lowercase, replace non-alphanum with _, strip ends
    value = str(value).lower()
    value = re.sub(r'[^a-z0-9]+', '_', value)
    return value.strip('_')

def _path_norm(value: str) -> str:
    """Normalize path-like strings (convert / { } to safe chars)."""
    value = str(value)
    # Replace / with .
    value = value.replace('/', '.')
    # Replace { } with _
    value = value.replace('{', '_').replace('}', '_')
    return value

def _hash8(value: str) -> str:
    """Stable short hash (8 chars)."""
    return hashlib.sha256(str(value).encode('utf-8')).hexdigest()[:8]

class TransformRegistry:
    """Registry of standard transforms."""
    
    @staticmethod
    def apply(value: Any, name: str, args: Dict[str, Any] = None) -> Any:
        args = args or {}
        
        if name == "lower":
            return str(value).lower()
        elif name == "upper":
            return str(value).upper()
        elif name == "strip":
            return str(value).strip()
        elif name == "replace":
            old = args.get("old", "")
            new = args.get("new", "")
            return str(value).replace(old, new)
        elif name == "slugify":
            return _slugify(str(value))
        elif name == "path_norm":
            return _path_norm(str(value))
        elif name == "hash8":
            return _hash8(str(value))
        
        # Pass through if unknown (or log warning)
        return value

def apply_transforms(value: Any, transforms: list) -> Any:
    """Apply a list of TransformV3 objects to a value."""
    result = value
    for transform in transforms:
        result = TransformRegistry.apply(result, transform.name, transform.args)
    return result

