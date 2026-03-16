# CST Extractors Developer Guide

## Overview

CST (Concrete Syntax Tree) extractors are semantic artifact extractors that use regex patterns and structural analysis (indentation, braces, decorators) rather than true AST semantics. This approach is honest about what we're doing: **structural slicing with semantic labels**.

### Architecture Layers

Extraction is split into three explicit layers:

1. **Locator (CST / Regex)**: Finds candidate anchors (decorators, class defs, assignments, attributes). Framework-agnostic and cheap.

2. **Slicer (CST-aware)**: Converts anchors into safe spans. Handles indentation, braces, decorators, triple-quoted strings, comments. **Shared across all extractors** via `BlockSlicer`.

3. **Labeler (Semantic)**: Classifies spans (model, route, view, controller, schema). Adds metadata, confidence, symbol paths. Framework-specific, but not responsible for slicing.

## When to Use SpecRunner vs Imperative Code

### Use SpecRunner When:

- Standard patterns: routes, models, controllers, services
- Single regex pattern per artifact type
- Standard block boundaries (decorator stacks, class blocks, function blocks)
- **80% of extractors should use SpecRunner**

**Example**: FastAPI routes, NestJS controllers, Flask routes

### Use Imperative Code When:

- Complex multi-stage parsing (e.g., Jupyter notebook cells, OpenAPI YAML parsing)
- Custom file format handling (e.g., Vue SFC `<script>` extraction)
- Multiple interdependent patterns
- Special edge cases requiring custom logic

**Example**: Jupyter notebooks (JSON parsing + code extraction), Vue components (SFC format)

### Decision Flowchart

```
Is it a standard pattern (route/model/controller)?
├─ Yes → Use SpecRunner
└─ No → Does it require custom file format parsing?
    ├─ Yes → Use Imperative (but still use BlockSlicer for spans)
    └─ No → Use SpecRunner
```

## Anchor Strategies Reference

The `SpecRunner` supports the following anchor strategies for extracting code blocks:

### `python_decorator`

Finds decorator stack start and the function/class after it. Extracts from first decorator to end of function/class.

**Use for**: Python decorators (`@app.route`, `@admin.register`)

**Example**:
```python
@decorator1
@decorator2
def my_function():
    pass
```
Extracts from `@decorator1` to end of `my_function`.

### `python_class`

Extracts a Python class block using indentation.

**Use for**: Python classes

**Example**:
```python
class MyModel(models.Model):
    field = models.CharField()
```
Extracts entire class block.

### `python_def`

Extracts a Python function block using indentation.

**Use for**: Python functions

**Example**:
```python
def my_function():
    return True
```
Extracts entire function block.

### `brace_block`

Extracts a block delimited by braces `{}`.

**Use for**: TypeScript/JavaScript classes, C# classes, PHP classes

**Example**:
```typescript
export class MyController {
  method() {}
}
```
Extracts from `export class` to matching `}`.

### `paren_block`

Extracts a block delimited by parentheses `()`.

**Use for**: Function calls, array literals, decorator arguments

**Example**:
```python
Blueprint('api', __name__)
```
Extracts entire call including parentheses.

### `decorator_then_class`

Finds a decorator, then finds the class after it, then extracts the class block.

**Use for**: TypeScript/JavaScript decorators (`@Controller`, `@Injectable`)

**Example**:
```typescript
@Controller('users')
export class UserController {
  // ...
}
```
Extracts from `export class` to matching `}`.

## Confidence and Signature Quality Rules

### Confidence Scores

Confidence is a float in the range [0.0, 1.0] indicating how certain the extractor is that the match is correct.

- **≥ 0.95**: Very high confidence (strong pattern match, unambiguous)
- **≥ 0.8**: High confidence (good pattern match, likely correct)
- **< 0.8**: Medium/low confidence (weaker pattern, may have false positives)

### Signature Quality

Signature quality is automatically calculated from confidence:

- **`confidence ≥ 0.95`** → `signature_quality = "strong"`
- **`confidence ≥ 0.8`** → `signature_quality = "medium"`
- **`confidence < 0.8`** → `signature_quality = "weak"`

Strong signatures are used for deterministic artifact IDs. Weak signatures fall back to offset-based hashing.

## How to Add a New Extractor

### Step 1: Create Extractor File

Create `ragchunk/src/ragchunk/extractors/<framework>_v2.py`:

```python
"""<Framework> v2: Spec-driven CST extractor."""

from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.helpers import CSTExtractorHelper
from ragchunk.extractors.cst.spec import ExtractorSpec, MatcherSpec
from ragchunk.extractors.cst.spec_runner import SpecRunner

# Define spec
_my_framework_spec = ExtractorSpec(
    name="my_framework_v2",
    framework="my_framework",
    language="python",  # or "typescript", "c_sharp", etc.
    version="2.0.0",
    supports_content_indicators=["my_framework", "@my_decorator"],
    requires_imports=["my_framework"],
    matchers=[
        MatcherSpec(
            artifact_type="my_artifact",
            regex=r"@my_decorator\s*\(\s*['\"]([^'\"]+)['\"]",
            anchor_strategy="python_decorator",
            signature_builder=lambda m: f"route:{m['match'].group(1)}",
            metadata_builder=lambda m: {"match_reason": f"Found @my_decorator"},
            confidence_builder=lambda m: 0.95,
        )
    ],
)

class MyFrameworkV2Extractor(CSTArtifactExtractor):
    def __init__(self):
        self.runner = SpecRunner(_my_framework_spec)
        self.helper = CSTExtractorHelper()

    def supports_file(self, file_path: str, content: str) -> bool:
        if not file_path.endswith(".py"):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self, source_ref: SourceRef, file_path: str, content: str, parser_metadata: dict
    ) -> Iterator[Artifact]:
        raw_artifacts = self.runner.extract_artifacts(content, file_path)
        
        for raw in raw_artifacts:
            metadata = raw["metadata"]
            artifact = self.helper.create_artifact(
                source_ref=source_ref,
                file_path=file_path,
                artifact_type=raw["artifact_type"],
                content=raw["content"],
                signature=metadata["signature"],
                confidence=metadata["confidence"],
                start_line=raw["start_line"],
                end_line=raw["end_line"],
                start_byte=raw["start_byte"],
                end_byte=raw["end_byte"],
                parser_metadata=parser_metadata,
                framework=metadata["framework"],
                language=metadata["language"],
                extractor_name=metadata["extractor"],
                extractor_version=metadata["extractor_version"],
                match_reason=metadata.get("match_reason"),
                symbol_path=metadata.get("symbol_path"),
            )
            yield artifact

    def get_artifact_types(self) -> list[str]:
        return ["my_artifact"]

    def get_extractor_version(self) -> str:
        return "2.0.0"
```

### Step 2: Add Fixtures

Create at least one fixture file in `tests/fixtures/<language>/` or `tests/fixtures/ast/`:

```python
# tests/fixtures/ast/my_framework_example.py
from my_framework import app

@app.route("/api/users")
def get_users():
    return []
```

### Step 3: Register Extractor

Add to `ragchunk/src/ragchunk/extract/cst/registry.py` in `_register_default_cst_extractors()`:

```python
try:
    from ragchunk.extractors.my_framework_v2 import MyFrameworkV2Extractor
    if "my_framework_v2" not in cst_extractor_registry._extractors:
        cst_extractor_registry.register("my_framework_v2", MyFrameworkV2Extractor)
except ImportError:
    pass
```

### Step 4: Run Smoke Tests

The smoke test harness (`tests/test_extractor_fixtures_smoke.py`) will automatically test your extractor if you add it to `EXTRACTOR_FIXTURE_MAP`:

```python
EXTRACTOR_FIXTURE_MAP = {
    # ... existing mappings ...
    "my_framework_v2": ["tests/fixtures/ast/my_framework_example.py"],
}
```

Run tests:
```bash
pytest tests/test_extractor_fixtures_smoke.py::test_extractor_smoke[my_framework_v2]
```

## Minimal Complete Example

Here's a complete, working spec-driven extractor (FastAPI):

```python
"""FastAPI v2: Spec-driven CST extractor."""

from typing import Iterator

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.helpers import CSTExtractorHelper
from ragchunk.extractors.cst.spec import ExtractorSpec, MatcherSpec
from ragchunk.extractors.cst.spec_runner import SpecRunner


def _build_signature(match_data: dict) -> str:
    """Build signature from match data."""
    match = match_data["match"]
    method = match.group(1).upper()
    path = match.group(2)
    return f"{method}:{path}"


def _build_metadata(match_data: dict) -> dict:
    """Build metadata from match data."""
    match = match_data["match"]
    file_path = match_data["file_path"]
    method = match.group(1).upper()
    path = match.group(2)
    
    return {
        "method": method,
        "path": path,
        "match_reason": f"@app.{method.lower()} decorator found with path '{path}'",
        "symbol_path": f"{file_path}::route.{path}" if file_path else None,
    }


def _build_confidence(match_data: dict) -> float:
    """Build confidence score."""
    return 0.95


# Define FastAPI extractor spec
_fastapi_spec = ExtractorSpec(
    name="fastapi_v2",
    framework="fastapi",
    language="python",
    version="2.0.0",
    supports_content_indicators=["fastapi", "@app.", "@router."],
    requires_imports=["fastapi"],
    matchers=[
        MatcherSpec(
            artifact_type="fastapi_route",
            regex=r"@(?:app|router)\.(get|post|put|delete|patch|head|options)\s*\(\s*['\"]([^'\"]+)['\"]",
            anchor_strategy="python_decorator",
            signature_builder=_build_signature,
            metadata_builder=_build_metadata,
            confidence_builder=_build_confidence,
        )
    ],
)


class FastAPIV2Extractor(CSTArtifactExtractor):
    """Extract FastAPI routes using spec-driven CST extraction."""

    def __init__(self):
        self.runner = SpecRunner(_fastapi_spec)
        self.helper = CSTExtractorHelper()

    def supports_file(self, file_path: str, content: str) -> bool:
        if not file_path.endswith(".py"):
            return False
        return self.runner.supports_file(file_path, content)

    def extract_from_file(
        self, source_ref: SourceRef, file_path: str, content: str, parser_metadata: dict
    ) -> Iterator[Artifact]:
        raw_artifacts = self.runner.extract_artifacts(content, file_path)
        
        for raw in raw_artifacts:
            metadata = raw["metadata"]
            artifact = self.helper.create_artifact(
                source_ref=source_ref,
                file_path=file_path,
                artifact_type=raw["artifact_type"],
                content=raw["content"],
                signature=metadata["signature"],
                confidence=metadata["confidence"],
                start_line=raw["start_line"],
                end_line=raw["end_line"],
                start_byte=raw["start_byte"],
                end_byte=raw["end_byte"],
                parser_metadata=parser_metadata,
                framework=metadata["framework"],
                language=metadata["language"],
                extractor_name=metadata["extractor"],
                extractor_version=metadata["extractor_version"],
                match_reason=metadata.get("match_reason"),
                symbol_path=metadata.get("symbol_path"),
                extra_metadata={"method": metadata.get("method"), "path": metadata.get("path")},
            )
            yield artifact

    def get_artifact_types(self) -> list[str]:
        return ["fastapi_route", "fastapi_dependency"]

    def get_extractor_version(self) -> str:
        return "2.0.0"
```

This extractor is **≤70 LOC** and uses only `SpecRunner` + `BlockSlicer` - no custom block slicing logic.

## Best Practices

1. **Always use `BlockSlicer`** for block boundaries - never implement custom slicing
2. **Use `CSTExtractorHelper.create_artifact()`** to ensure metadata contract compliance
3. **Include `match_reason`** in metadata - it's required
4. **Set `symbol_path`** when possible for better traceability
5. **Use appropriate confidence scores** - be conservative
6. **Test with smoke tests** - add fixtures and run the harness
7. **Keep extractors small** - if >100 LOC, consider splitting or using imperative code

## API Surface Locking

The following APIs are considered **stable infrastructure** and should not be modified without careful consideration:

- **`BlockSlicer`**: All span derivation logic must go through `BlockSlicer` methods. Do not implement span math outside the slicer.
- **`SpecRunner`**: The spec-driven execution engine. Anchor strategies should be implemented in `BlockSlicer`, not `SpecRunner`.
- **`ExtractorSpec`, `MatcherSpec`**: The declarative spec definitions. These are the contract for spec-driven extractors.
- **`CSTExtractorHelper.create_artifact()`**: The standardized artifact creation method. All extractors must use this to ensure metadata contract compliance.

### Rules for Changes

1. **Do not implement span math outside `BlockSlicer`**: If you need a new anchor strategy, add it to `BlockSlicer` as a static method, then reference it from `SpecRunner`.
2. **Add anchor strategies to slicer, not spec runner**: When a new anchor strategy is needed, implement it in `BlockSlicer` first, then update `SpecRunner._extract_span()` to call it.
3. **Any change to slicer or spec runner requires**: A new test first (unit or fixture), plus all goldens passing.

## Troubleshooting

### Extractor not finding matches

- Check `supports_file()` logic - is it too restrictive?
- Verify regex pattern matches your fixture
- Check anchor strategy - is it appropriate for your language?

### Spans are incorrect

- Verify anchor strategy matches your code structure
- Check `BlockSlicer` methods handle your language correctly
- Consider using imperative code if spans are too complex

### IDs are not deterministic

- Ensure `symbol_signature` is stable across formatting changes
- Check that hash inputs (source_ref, file_path, artifact_type, signature) are consistent
- Verify `extractor_version` is set correctly

## Further Reading

- [`ragchunk/docs/semantic_cst_extraction_plan.md`](semantic_cst_extraction_plan.md) - Architecture overview
- [`ragchunk/docs/semantic_cst_hardening_plan.md`](semantic_cst_hardening_plan.md) - Hardening guidelines
- [`ragchunk/src/ragchunk/extractors/fastapi_v2.py`](../src/ragchunk/extractors/fastapi_v2.py) - Complete spec-driven example
- [`ragchunk/src/ragchunk/extractors/django_v2.py`](../src/ragchunk/extractors/django_v2.py) - Canonical imperative example

