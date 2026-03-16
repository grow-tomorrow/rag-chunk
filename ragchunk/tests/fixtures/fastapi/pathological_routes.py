"""Pathological FastAPI routes fixture.

This fixture intentionally tries to break the slicer with tricky syntax:
- Stacked decorators
- async def
- Triple-quoted docstrings with fake "dedented" code
- Inner string literals containing "def" or "class"
"""

from fastapi import FastAPI, Depends

app = FastAPI()


@app.get("/simple")
def simple_route():
    """Simple route."""
    return {"status": "ok"}


@app.post("/stacked")
@staticmethod
@deprecated
async def stacked_decorators():
    """Route with stacked decorators."""
    return {"status": "ok"}


@app.put("/triple-quote-trap")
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


@app.delete("/string-literal-trap")
def string_literal_trap():
    """Route with string literals containing def/class."""
    example = "def example_function(): class ExampleClass: pass"
    return {"example": example}


@app.patch("/nested-triple-quotes")
async def nested_triple_quotes():
    """Route with nested triple quotes in docstring.
    
    This has a triple-quoted string inside:
    \"\"\"
    This is inside the docstring
    \"\"\"
    
    And more code that looks real:
        def nested():
            return True
    """
    return {"status": "ok"}


@app.get(path="/keyword-arg-path")
def keyword_arg_route():
    """Route using keyword argument path=."""
    return {"status": "ok"}


@app.post(path="/users/{user_id}/posts/{post_id}")
def nested_path_params(user_id: int, post_id: int):
    """Route with nested path parameters."""
    return {"user_id": user_id, "post_id": post_id}


@app.put(
    path="/multiline-decorator"
)
def multiline_decorator_route():
    """Route with multiline decorator argument."""
    return {"status": "ok"}

