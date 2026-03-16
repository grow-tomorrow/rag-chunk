"""Pathological Python fixture: stacked decorators + async + triple-quoted docstrings.

This fixture tests CST robustness with:
- Stacked decorators
- async def
- Triple-quoted docstrings with misleading dedent
- String literals containing "def" or "class"
"""

from functools import wraps
from typing import Callable

def deprecated(func: Callable):
    """Deprecated decorator."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

@app.route("/stacked")
@staticmethod
@deprecated
async def stacked_decorators():
    """Route with stacked decorators."""
    return {"status": "ok"}

@app.route("/triple-quote-trap")
async def triple_quote_trap():
    """
    This docstring contains fake code that looks dedented:
    
    def fake_function():
        class FakeClass:
            pass
    
    But it's all inside the docstring, so it shouldn't confuse the slicer.
    """
    # Real code here
    fake_code = """
    def inner_def():
        class inner_class:
            pass
    """
    return {"status": "ok", "code": fake_code}

@app.route("/string-literal-trap")
def string_literal_trap():
    """Route with string literals containing def/class."""
    example = "def example_function(): class ExampleClass: pass"
    return {"example": example}
