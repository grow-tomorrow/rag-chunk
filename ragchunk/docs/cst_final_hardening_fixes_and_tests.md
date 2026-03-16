# CST Extractor Final Hardening: Suggested Fixes + Additional Tests

## Objective

You have a solid semantic CST extraction architecture with: -
centralized slicing (`BlockSlicer`) - spec-driven extraction
(`SpecRunner`) - standardized artifact creation (`CSTExtractorHelper`) -
representative spec-driven extractors (FastAPI/NestJS/Vue)

This plan focuses on **final hardening**: - eliminate one fragile
correctness pattern - add a small set of **pathological tests/fixtures**
that catch real-world regressions - lock the CST API surface so changes
are boring and safe

This is intentionally small and high-ROI.

------------------------------------------------------------------------

## A) Suggested Fixes (Small but Important)

### A1) Move `decorator_then_class` offset logic into `BlockSlicer`

#### Problem

`SpecRunner._extract_span()` currently implements `decorator_then_class`
using a substring search and manual absolute offset correction.

This is correct as written, but fragile: - similar anchor strategies
will be added later - substring match offsets are easy to implement
incorrectly - span math should live in the slicer, not the runner

#### Required Change

1.  Add a slicer API:

```{=html}
<!-- -->
```
    BlockSlicer.find_exported_class_after_decorator(
        content: str,
        decorator_pos: int,
    ) -> Optional[tuple[int,int]]

Return: - `class_start` (absolute) - `class_end` (absolute,
brace-balanced)

2.  Update `SpecRunner`:

-   Replace `decorator_then_class` strategy implementation to call the
    slicer method.
-   Ensure all returned positions are absolute.

#### Acceptance Criteria

-   No regex substring searches in `SpecRunner` that require manual
    offset addition.
-   All span derivation calls go through slicer APIs.

------------------------------------------------------------------------

### A2) Tighten FastAPI supports indicators (optional, low-risk)

#### Current

FastAPI spec uses: -
`supports_content_indicators=["fastapi", "@app.", "@router."]` -
`requires_imports=["fastapi"]`

#### Suggested improvement

Prefer stronger indicators: - `from fastapi` or `import fastapi` -
`FastAPI(`

Example: -
`supports_content_indicators=["from fastapi", "FastAPI(", "@app.", "@router."]`

#### Acceptance Criteria

-   No drop in true-positive extraction in fixtures
-   Fewer false positives in random python files

------------------------------------------------------------------------

### A3) Align advertised artifact types (optional cleanup)

`FastAPIV2Extractor.get_artifact_types()` returns: -
`["fastapi_route", "fastapi_dependency"]`

But current matcher emits only `fastapi_route`.

Options: - Remove `fastapi_dependency` from `get_artifact_types()`, or -
Add a second matcher later for dependency artifacts

#### Acceptance Criteria

-   `get_artifact_types()` reflects what is emitted (or is intentionally
    forward-looking with tests).

------------------------------------------------------------------------

## B) Additional Tests / Fixtures (High ROI)

The smoke test and family goldens are already strong.\
The remaining risk is **slicer edge cases** that still pass happy-path
fixtures.

Add a small number of "pathological" fixtures, one per language family.

------------------------------------------------------------------------

### B1) Python pathological fixture: decorators + async + triple quotes + misleading dedent

Create:

    tests/fixtures/fastapi/pathological_routes.py

Must include: - stacked decorators - `async def` - triple-quoted
docstring inside the route function containing lines that appear
dedented - an inner string literal that includes `def`/`class` text (to
avoid false token triggers)

Add assertions: - extraction does not truncate early - `end_line`
includes the full function block - span boundaries remain valid

------------------------------------------------------------------------

### B2) JS/TS pathological fixture: braces inside comments + template strings

Create:

    tests/fixtures/nestjs/pathological_controller.ts

Must include: - braces `{}` inside `/* ... */` block comments - braces
inside `// ...` line comments - template string with `${}` and braces
inside the string - decorator stack preceding exported class

Assertions: - extractor does not overrun the class - extractor does not
terminate early - artifact spans are stable and deterministic

------------------------------------------------------------------------

### B3) Vue/SFC pathological fixture: script setup + lang=ts + template-only variation

Create:

    tests/fixtures/vue/pathological_component.vue

Include at least one of each (either separate fixtures or combined): -
`<script setup lang="ts">` - `<script lang="ts">` (non-setup) -
template-only SFC (no script block)

Assertions: - when script exists: emitted span matches intended script
content - template-only file does not crash (can emit 0 artifacts) - IDs
deterministic

------------------------------------------------------------------------

### B4) Add focused slicer unit tests (beyond fixtures)

You already have: - `tests/test_block_slicer_python.py`

Add:

    tests/test_block_slicer_pathological.py

Include tests for: - python triple-quote docstring containing misleading
indentation and quotes - brace slicer ignoring braces inside: - block
comments - line comments - template strings

#### Acceptance Criteria

-   Tests fail if slicer incorrectly counts braces or ends python blocks
    inside triple quotes.

------------------------------------------------------------------------

## C) Lock the CST API Surface (Process Hardening)

Now that this is infrastructure-grade, enforce these rules:

1.  Treat these as stable public APIs:

-   `BlockSlicer`
-   `SpecRunner`
-   `ExtractorSpec`, `MatcherSpec`
-   `CSTExtractorHelper.create_artifact()`

2.  Rule: any change to slicer or spec runner requires:

-   a new test first (unit or fixture)
-   plus all goldens passing

3.  Add a short developer note to `docs/extractors_cst.md`:

-   "Do not implement span math outside `BlockSlicer`."
-   "Add an anchor strategy to slicer, not spec runner, when needed."

------------------------------------------------------------------------

## Completion Checklist

-   [ ] `decorator_then_class` span derivation moved into `BlockSlicer`
-   [ ] Pathological fixtures added for:
    -   Python
    -   JS/TS
    -   Vue/SFC
-   [ ] New slicer unit tests added for pathological cases
-   [ ] Goldens + smoke tests pass
-   [ ] FastAPI supports indicators tightened (optional)
-   [ ] FastAPI advertised artifact types aligned (optional)

------------------------------------------------------------------------

## Expected Outcome

After this pass: - the most fragile offset logic is eliminated - slicer
edge cases are covered by tests - regressions will fail CI loudly - the
CST extraction layer is "finished infrastructure"
