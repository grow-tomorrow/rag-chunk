# Post-Implementation Hardening Plan (Semantic CST Extractors)

## Objective

The core semantic CST refactor is complete and architecturally sound.\
This plan focuses on **hardening**, **de-risking**, and **making
extension cheap**.

The goal of these steps is to move the system from:

> "Correct and production-ready"

to:

> "Difficult to regress, easy to extend, and boring to maintain."

This plan is intentionally incremental and evaluable.

------------------------------------------------------------------------

## Guiding Principles

1.  **Reduce bespoke code**
    -   Prefer specs over imperative extractors.
    -   Centralize logic in `SpecRunner` and `BlockSlicer`.
2.  **Prove stability**
    -   Deterministic IDs
    -   Safe spans
    -   No silent failures
3.  **Optimize for the *next* extractor**
    -   Adding extractor #27 should feel mechanical, not creative.

------------------------------------------------------------------------

## Step 1 --- Enforce Spec-Driven Extractors (Highest Leverage)

### Goal

Make the "spec-driven" path the *default*, not an unused abstraction.

### Required Work

Convert **three representative extractors** fully to `SpecRunner`:

1.  **Python backend**
    -   FastAPI *or* Flask
2.  **Brace-based backend**
    -   NestJS *or* ASP.NET WebAPI
3.  **Frontend SFC**
    -   Vue *or* Svelte

Each converted extractor must: - Contain **only**: - `ExtractorSpec` -
`MatcherSpec` definitions - Contain **no**: - custom block slicing -
`_find_*_end` helpers - direct regex-to-span logic outside the spec

### Acceptance Criteria

-   Each extractor ≤ \~50--70 LOC
-   All span logic flows through `SpecRunner + BlockSlicer`
-   Existing tests still pass

------------------------------------------------------------------------

## Step 2 --- Fixture-Based Smoke Test Harness (All Extractors)

### Goal

Catch crashes, ID instability, and span bugs across *all* extractors
with minimal effort.

### Required Work

Create:

    tests/test_extractor_fixtures_smoke.py

This test must: - Iterate over `tests/fixtures/<framework>/` - Run the
corresponding `<framework>_v2` extractor(s) - Assert for each file: - No
exceptions - At least zero artifacts (never crash) - All `artifact_id`s
are unique - IDs are deterministic (run extractor twice, IDs
identical) - `confidence` ∈ \[0.0, 1.0\] - Span invariants: - start ≤
end - spans within file bounds

### Fixture Requirement

-   Add **at least one** small fixture file per extractor
-   Fixtures do **not** need to be perfect or exhaustive

------------------------------------------------------------------------

## Step 3 --- Golden Tests by Language Family (Not Per Framework)

### Goal

Catch semantic regressions without writing 26 nearly identical golden
tests.

### Required Work

Add golden tests for **five language families**:

1.  Python (e.g. FastAPI or Flask)
2.  Node backend (NestJS)
3.  Frontend SFC (Vue or Svelte)
4.  C# backend (ASP.NET WebAPI)
5.  Notebook (Jupyter)

Each golden test should assert: - Artifact types emitted - Signatures -
Line ranges - Confidence ordering (where applicable)

### Explicit Non-Goal

Do **not** create golden tests for every extractor yet.

------------------------------------------------------------------------

## Step 4 --- Tighten Artifact ID Contract

### Goal

Guarantee long-term ID stability for upserts, diffs, and re-indexing.

### Required Work

1.  Rename legacy naming:
    -   `ast_artifact_id` → `artifact_id` or `cst_artifact_id`
2.  Explicitly define hash inputs:
    -   source_ref / repo_id
    -   file path
    -   extractor name
    -   extractor version
    -   artifact type
    -   signature
    -   start_byte, end_byte
3.  Add tests:
    -   Changing **non-hash metadata** must *not* change ID
    -   Changing any hash input *must* change ID

------------------------------------------------------------------------

## Step 5 --- Developer Guide for CST Extractors

### Goal

Make extractor #27 trivial to add without tribal knowledge.

### Required Work

Create:

    docs/extractors_cst.md

Must include: - When to use `SpecRunner` vs imperative code - Supported
`anchor_strategy` values - Confidence and `signature_quality` rules -
How to add fixtures - How to register extractors - A **minimal complete
example** of a spec-driven extractor

------------------------------------------------------------------------

## Completion Checklist

Cursor should confirm when all items below are true:

-   [ ] At least 3 extractors fully spec-driven
-   [ ] No extractor contains custom block slicing helpers
-   [ ] Smoke test runs across all fixtures
-   [ ] Golden tests exist for 5 language families
-   [ ] Artifact ID contract is explicit and tested
-   [ ] Developer guide exists and is accurate

------------------------------------------------------------------------

## Expected Outcome

After this plan: - Extractors are boring to maintain - Regressions are
caught quickly - New frameworks can be added mechanically - The semantic
CST layer is *locked in*

This is the point where you stop "building" the system and start *using*
it.
