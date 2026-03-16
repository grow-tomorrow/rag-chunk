# Semantic CST Extraction Refactor Plan

## Objective

Refactor the existing framework-specific extractors (Django, FastAPI,
Flask, ASP.NET, etc.) into a **robust, semantic CST-based extraction
library**.

This plan formalizes what the system actually does today: - Concrete
Syntax Tree--style slicing (regex + indentation / braces) - Followed by
**semantic labeling**, not true AST semantics

The goal is correctness, determinism, low false positives, and long-term
maintainability across \~24 extractors.

------------------------------------------------------------------------

## Core Principles

1.  **Be honest about semantics**
    -   These extractors are *not* AST or compiler-level semantic
        analyzers.
    -   They are CST-based structural slicers with semantic labels
        layered on top.
2.  **Centralize correctness**
    -   Block boundary logic (indentation, decorators, strings,
        comments) must exist in one place.
    -   Bugs should be fixed once, not 24 times.
3.  **Declarative where possible**
    -   Most extractors differ only by regex patterns and labels.
    -   Boilerplate should be replaced with a spec-driven system.
4.  **Deterministic output**
    -   Stable artifact IDs.
    -   Consistent metadata.
    -   Reproducible indexing.

------------------------------------------------------------------------

## Architecture Overview

Extraction is split into three explicit layers:

### A) Locator (CST / Regex)

-   Finds candidate anchors (decorators, class defs, assignments,
    attributes).
-   Framework-agnostic and cheap.

### B) Slicer (CST-aware)

-   Converts anchors into safe spans.
-   Handles indentation, braces, decorators, triple-quoted strings,
    comments.
-   **Shared across all extractors.**

### C) Labeler (Semantic)

-   Classifies spans (model, route, view, controller, schema).
-   Adds metadata, confidence, symbol paths.
-   Framework-specific, but not responsible for slicing.

------------------------------------------------------------------------

## Step 1 --- Rename and Restructure Base Abstractions

### Replace misleading AST naming

Create: - `CSTArtifactExtractor` - (Optional later) real
`ASTArtifactExtractor` for compiler-backed passes

Existing extractors should migrate from `ASTArtifactExtractor` →
`CSTArtifactExtractor`.

### Base responsibilities

`CSTArtifactExtractor` must provide: - `supports_file(path, content)` -
`extract_artifacts(path, content)` - helpers: - deterministic ID
generation - span metadata calculation - optional token estimation

------------------------------------------------------------------------

## Step 2 --- Shared Block Slicer (Critical)

Create:

    ragchunk/extractors/cst/block_slicer.py

### Required functionality

The slicer is the single source of truth for block boundaries.

Minimum APIs: - `find_line_start` - `find_line_end` - `line_indent` -
`python_find_decorator_stack_start` - `python_find_def_or_class_after` -
`python_find_block_end_by_indent` - `brace_find_block_end` (C#/JS/PHP) -
`csharp_find_attribute_stack_start`

### Correctness requirements

Must correctly handle: - Python triple-quoted strings (`'''` and
`"""`) - Escaped quotes - Multiline comments - Decorator / attribute
stacks - `async def` - Blank lines between decorators and defs

### Tests (mandatory)

Add:

    tests/test_block_slicer_python.py

Cover: - stacked decorators - docstrings - nested defs/classes -
multiline strings that fake dedents

------------------------------------------------------------------------

## Step 3 --- Spec-Driven Extractors

Introduce a declarative system to remove boilerplate.

Create:

    ragchunk/extractors/cst/spec.py
    ragchunk/extractors/cst/spec_runner.py

### ExtractorSpec

Defines: - name - framework - language - supports rules - matcher list

### MatcherSpec

Defines: - artifact_type - regex - anchor strategy - signature builder -
metadata builder - confidence builder

### Benefits

-   80% of extractors become data, not code.
-   Consistent behavior across all frameworks.
-   Easy to add new frameworks safely.

------------------------------------------------------------------------

## Step 4 --- Standardize ArtifactRecord Output

All extractors must emit consistent records.

### Required fields

-   artifact_id (deterministic hash)
-   artifact_type
-   signature
-   content
-   span metadata (line/col/byte)
-   source_ref

### Required metadata

-   language
-   framework
-   extractor
-   extractor_version
-   confidence (0--1)
-   match_reason
-   symbol_path (when possible)
-   signature_quality (`strong | medium | weak`)

------------------------------------------------------------------------

## Step 5 --- Django v2: Canonical Semantic CST Extractor

Create:

    ragchunk/extractors/django_v2.py

Keep the existing `django.py` temporarily for reference.

### Django supports_file rules

Two-stage gating:

**Stage 1 --- Path hints** - `models.py`, `views.py`, `urls.py`,
`admin.py`, `serializers.py`

**Stage 2 --- Content indicators** - `from django...` - `models.Model` -
`urlpatterns = [` - `django.urls`

Avoid substring-only detection.

------------------------------------------------------------------------

### Django artifact types

Emit typed artifacts: - `django.route_list` - `django.route` -
`django.model` - `django.view_function` - `django.view_class` -
`django.admin`

Add serializers/forms/signals later if needed.

------------------------------------------------------------------------

### Matcher examples

**Models** - Regex: `class X(...models.Model...)` - Strategy:
`python_class_block` - Confidence: ≥ 0.95

**Routes** - Regex: `urlpatterns = [` - Strategy: assignment block -
Confidence: 0.9 with django.urls import

**Views** - Function views: `def foo(request, ...)` - Class views:
subclasses of View / APIView - Confidence varies by base class match

**Admin** - `@admin.register` - `admin.site.register(...)`

------------------------------------------------------------------------

### Django-specific improvements vs current code

-   Stronger framework detection
-   Typed artifacts instead of generic class/function
-   Deterministic IDs
-   Confidence scoring
-   De-duplication of overlapping spans

------------------------------------------------------------------------

## Step 6 --- Tests and Fixtures (Required)

Add:

    tests/fixtures/django/
      urls_basic.py
      models_basic.py
      admin_basic.py

Add:

    tests/test_django_v2_extractor.py

Assert: - correct artifact counts - signatures - spans - confidence
thresholds - deterministic IDs

------------------------------------------------------------------------

## Step 7 --- Apply Pattern to All 24 Extractors

For each framework: 1. Create `<framework>_v2.py` 2. Use spec-driven
extractor 3. Reuse shared slicer 4. Add 1--2 fixtures 5. Add golden
tests 6. Deprecate old extractor after parity

------------------------------------------------------------------------

## What This Delivers

-   A **semantic CST extraction layer** that is:
    -   honest
    -   deterministic
    -   testable
    -   extensible
-   No false promise of compiler-level semantics
-   Clean separation between slicing and meaning
-   A single Django implementation as the gold standard

------------------------------------------------------------------------

## Future Extensions (Explicitly Out of Scope)

-   True AST semantics
-   Type resolution
-   Call graph analysis

Those belong in a *separate* semantic pass layered on top of this CST
foundation.

------------------------------------------------------------------------

## Summary

This plan upgrades the system from: \> "24 handwritten regex extractors
that mostly work"

to: \> "A principled semantic CST extraction library with shared
correctness, clear semantics, and repeatable patterns."

This is the right foundation for long-term RAG correctness.
