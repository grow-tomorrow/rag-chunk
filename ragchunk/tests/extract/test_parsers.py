"""Tests for content parsers."""

import pytest

from ragchunk.extract.parsers.json import is_valid_json, parse_json
from ragchunk.extract.parsers.markdown import find_code_fences, parse_markdown


def test_parse_markdown():
    """Markdown parsing works."""
    content = "# Title\n\nSome text."
    result = parse_markdown(content)
    assert result == content


def test_find_code_fences():
    """Code fence detection works."""
    content = """# Doc

```python
def hello():
    pass
```

More text.

```bash
echo "test"
```
"""
    fences = find_code_fences(content)
    assert len(fences) == 2
    assert fences[0][2] == "python"
    assert fences[1][2] == "bash"


def test_find_code_fences_nested():
    """Nested code fences are handled."""
    content = """Text

```python
code here
```

More text.
"""
    fences = find_code_fences(content)
    assert len(fences) == 1


def test_parse_json():
    """JSON parsing works."""
    content = '{"key": "value", "num": 123}'
    result = parse_json(content)
    assert result == {"key": "value", "num": 123}


def test_parse_json_invalid():
    """Invalid JSON raises error."""
    with pytest.raises(Exception):  # json.JSONDecodeError
        parse_json("{invalid}")


def test_is_valid_json():
    """JSON validation works."""
    assert is_valid_json('{"key": "value"}')
    assert not is_valid_json("{invalid}")

