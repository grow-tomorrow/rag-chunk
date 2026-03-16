# Spec v3 for CST Extractors (Ragchunk) — Cursor Implementation Plan

This document defines **Spec v3** for spec-driven CST extractors and provides a concrete migration plan to update all existing extractors to follow the new patterns.

It is written to be handed directly to Cursor for implementation and review.

---

## 0) Objectives

1. Make extractors **data-first**: most extractors should be authored without custom Python callbacks.
2. Improve correctness:
   - Fewer false positives (better gating and negative patterns)
   - Better span extraction (parameterized anchors + pipelines)
   - Built-in deduplication and overlap resolution
3. Improve maintainability:
   - Shared, reusable transforms (normalize paths, slugify, hashing, etc.)
   - Standard metadata fields across frameworks
4. Keep escape hatches: allow custom Python hooks only when truly needed.

---

## 1) Current State (Spec v2)

Spec v2 roughly supports:
- supports_file via simple substring checks
- matchers with regex
- an `anchor_strategy` string mapped to a fixed slicer routine
- custom Python `signature_builder`, `metadata_builder`, `confidence_builder`

### Known pain points
- too much custom code per extractor
- no standard deduplication / overlap policy
- symbol paths often unstable
- gating is basic (no AND/OR rules or scoring)
- anchors are coarse-grained (few strategies only)

---

## 2) Spec v3: Data Model (Schema)

Implement in: `ragchunk/extractors/cst/spec_v3.py` (or `spec.py` with v3 additions if you prefer)

### 2.1) Core Types

#### `ExtractorSpecV3`
Fields:
- `name: str`
- `framework: str`
- `language: str`
- `version: str`
- `description: str | None`

**File gating**
- `file_globs_include: list[str] | None` (e.g. ["**/*.py"])
- `file_globs_exclude: list[str] | None` (e.g. ["**/migrations/**", "**/node_modules/**"])
- `path_substrings_any: list[str] | None`
- `content_indicators_any: list[str] | None`
- `content_indicators_all: list[str] | None`
- `imports_any: list[str] | None` (simple substring checks by default; can be upgraded later)
- `min_indicator_hits: int | None` (e.g. require 2 of indicators_any)
- `supports_score_threshold: float | None` (optional, see scoring below)

**Matcher pipeline**
- `matchers: list[MatcherSpecV3]`

**Dedup and overlap**
- `dedupe: DedupePolicyV3 | None`
- `overlap: OverlapPolicyV3 | None`

**Defaults**
- `defaults: SpecDefaultsV3 | None` (common templates/metadata)

#### `MatcherSpecV3`
Fields:
- `id: str` (stable identifier, e.g. "route_decorator")
- `artifact_type: str`
- `patterns: list[RegexPatternV3]` (OR across patterns)
- `negative_patterns: list[RegexPatternV3] | None` (if any negative matches within candidate span => drop or lower confidence)
- `anchor: AnchorSpecV3`
- `fields: dict[str, FieldSpecV3]` (how to populate metadata fields)
- `signature: TemplateSpecV3` (template string + transforms)
- `symbol_path: TemplateSpecV3 | None`
- `confidence: ConfidenceSpecV3 | None`
- `max_span_bytes: int | None` (hard cap; truncate if needed with metadata note)
- `priority: int | None` (higher wins in overlap resolution)

#### `RegexPatternV3`
Fields:
- `regex: str`
- `flags: list[str] | None` (e.g. ["MULTILINE", "DOTALL"])
- `captures: dict[str, int | str] | None`
  - Map capture names to group index (int) or group name (str).
  - Example: {"method": 1, "path": 2}

#### `AnchorSpecV3`
V3 replaces `anchor_strategy: str` with a **pipeline**:

Fields:
- `language: str` (e.g. "python", "typescript", "generic")
- `steps: list[AnchorStepV3]`

#### `AnchorStepV3`
Each step expands or re-bases the span.

Fields:
- `op: str` (enum)
- `args: dict` (op-specific params)

Supported ops (initial set):
- `rebase_to_match_start` / `rebase_to_match_end`
- `expand_to_line_start` / `expand_to_line_end`
- `python_expand_decorator_stack` (with options)
- `python_expand_to_next_def_or_class` (uses slicer search)
- `python_expand_block_by_indent` (from def/class start)
- `ts_expand_to_exported_class_after_decorator` (uses slicer)
- `brace_expand_balanced_block` (from first '{' after a position)
- `paren_expand_balanced_block` (from first '(' after a position)
- `cap_max_bytes` (truncate)

Notes:
- Steps operate on a `(start, end)` tuple; start/end are byte offsets in the provided content.
- Some steps may return `None` => no artifact emitted.

#### `FieldSpecV3`
Defines how to create metadata fields.

Fields:
- `source: str` (enum)
  - `capture` (from regex group)
  - `const`
  - `template`
  - `derive` (built-in derive functions)
- `value: any` (depends on source)
- `transforms: list[TransformV3] | None`
- `required: bool | None` (if required and missing => drop artifact)

#### `TransformV3`
Fields:
- `name: str` (e.g. "lower", "upper", "strip", "path_norm", "slugify", "hash8", "replace")
- `args: dict | None`

Provide a standard library of transforms in `ragchunk/extractors/cst/transforms.py`.

#### `TemplateSpecV3`
Fields:
- `template: str` (e.g. "${method}:${path}")
- `transforms: dict[str, list[TransformV3]] | None`
  - Apply transforms per variable before substitution.

#### `ConfidenceSpecV3`
Fields:
- `base: float`
- `rules: list[ConfidenceRuleV3] | None`
- `clamp: tuple[float, float] | None` (default (0.0, 1.0))

#### `ConfidenceRuleV3`
Fields:
- `when: ConditionV3`
- `delta: float` (additive)
- or `set_to: float` (optional, mutually exclusive with delta)

#### `ConditionV3`
Minimal condition language:
- `any_of: list[ConditionV3] | None`
- `all_of: list[ConditionV3] | None`
- primitives:
  - `field_exists: str | None`
  - `content_contains: str | None` (search within candidate span)
  - `path_contains: str | None`
  - `regex_match: str | None` (applied to candidate span content)

#### `DedupePolicyV3`
Fields:
- `key_fields: list[str]`
  - Special keys allowed: `"artifact_type"`, `"signature"`, `"start_byte"`, `"end_byte"`
- `keep: str` enum: `"highest_confidence"` | `"first"` | `"largest_span"` | `"smallest_span"`

#### `OverlapPolicyV3`
Fields:
- `mode: str` enum:
  - `"keep_all"`
  - `"keep_best_by_priority_then_confidence"`
  - `"drop_nested_lower_priority"`
- `prefer_larger_span: bool | None`

#### `SpecDefaultsV3`
- `common_metadata: dict[str, any]` (injected into every artifact’s metadata)
- `default_confidence: float`
- `default_priority: int`

---

## 3) Spec v3 Runner

Create: `ragchunk/extractors/cst/spec_runner_v3.py`

Responsibilities:
1. `supports_file(file_path, content)` using the new gating rules:
   - glob include/exclude (use `fnmatch` or `pathlib.PurePosixPath.match`)
   - indicator scoring:
     - `any` lists contribute hits
     - `all` lists must all be present if configured
     - `min_indicator_hits` enforced
2. For each matcher:
   - for each pattern:
     - regex finditer
     - build `match_context`:
       - `captures` dict from configured capture map
       - `match_start`, `match_end`
   - compute span via anchor pipeline (uses `BlockSlicer`)
   - compute fields:
     - `capture` pulls from captures
     - `template` uses TemplateSpecV3 and transforms
     - `derive` uses built-in derive functions
   - build signature and symbol_path via templates
   - compute confidence via ConfidenceSpecV3
   - emit a raw artifact dict with:
     - `artifact_type`, `content`, `start_byte`, `end_byte`, `start_line`, `end_line`, `metadata`
3. Apply dedupe policy if configured.
4. Apply overlap policy if configured.

Implementation notes:
- Normalize newlines for line counting by counting `\n` in full content slices.
- Ensure spans are clamped within file length.
- If `max_span_bytes` is set, truncate `content` and set metadata: `{"truncated": true, "original_end_byte": ...}`.

---

## 4) BlockSlicer updates (needed for v3)

Your existing `BlockSlicer` is good. Add these improvements:

1. `python_find_decorator_stack_start` should optionally allow comments/blank lines between decorators:
   - Add param: `allow_comments_between: bool = True`
   - When True, treat lines starting with `#` as skippable while scanning up.
2. Add helper: `find_next_non_ws(content, pos)` and `find_prev_non_ws(...)` for anchor steps.
3. Add anchor helpers that v3 steps can call:
   - `python_expand_to_def_or_class_from(pos)` -> returns `(decorator_start, def_start, def_end)` or None
   - `find_first_char_after(pos, '{')` and `find_first_char_after(pos, '(')` that skip strings/comments when possible (optional; phase 2)

---

## 5) Updating Extractors: Standard Pattern

Goal: each extractor becomes a thin wrapper:
- `supports_file()` delegates to SpecRunnerV3
- `extract_from_file()` uses runner and `CSTExtractorHelper` to produce Artifacts

Template:

- `self.runner = SpecRunnerV3(spec)`
- `raw = self.runner.extract_artifacts(content, file_path)`
- yield helper.create_artifact(...)

No extractor should implement:
- custom regex loops
- custom slicing
- custom signature/metadata builders
unless unavoidable.

---

## 6) Spec v3 Examples (rewrite your 3 v2 extractors)

### 6.1) FastAPI v3 spec example

Matcher:
- pattern captures `method` and `path`
- anchor pipeline:
  1) rebase to match start
  2) python_expand_decorator_stack
  3) python_expand_to_next_def_or_class
  4) python_expand_block_by_indent (from def/class start)

Fields:
- method = capture(upper)
- path = capture(strip)
- has_dependency = derive(content_contains("Depends"), within span)

Signature:
- `${method}:${path}`

Symbol path:
- `${file_path}::route.${path|path_norm|slugify}`

Confidence:
- base 0.90
- +0.05 if span contains "Depends"
- +0.05 if content contains "APIRouter" or "FastAPI("

### 6.2) Vue v3 spec example

Gating:
- `.vue` include
- content contains `<script` and `vue`

Matcher 1: composables
- pattern: `function\s+(use\w+)\s*\(`
- anchor: brace_expand_balanced_block (start at match.start, then find first `{` after match)
- fields: `composable_name`
- signature: `composable:${composable_name}`

Matcher 2: defineComponent
- pattern: `defineComponent\s*\(`
- anchor: paren_expand_balanced_block (start at match.start, find first '(' then match parens)
- signature: `component:defineComponent`

NOTE: Vue extractors should still extract `<script>` content first, but in v3 this should be implemented as an optional **preprocessor**:
- `preprocess: { type: "vue_script_block" }` returning `(subcontent, offset)` so span/line offsets map back to original.

### 6.3) NestJS v3 spec example

Matcher:
- pattern: `@Controller\s*(?:\([^)]*\))?`
- anchor: ts_expand_to_exported_class_after_decorator
- fields: controller_name = derive(exported_class_name)
- signature: `controller:${controller_name}`
- symbol_path: `${file_path}::${controller_name}`

Similarly for Injectable and Module.

---

## 7) Migration Plan for the Rest of the Extractors

### 7.1) Inventory and Categorize
Cursor should:
1. List all current extractors under `ragchunk/extractors/**`.
2. Categorize by language + anchor needs:
   - Python decorator-based (FastAPI, Django, Flask, etc.)
   - Python class/def slicing (plain AST-ish)
   - TS/JS decorator-based (NestJS, TypeORM entities)
   - Brace-block (Java, JS, C#, etc.)
   - Mixed / special (Vue, Svelte, etc.)

### 7.2) Implement v3 Core First
Order:
1) Implement `spec_v3.py` types
2) Implement `transforms.py` standard transforms
3) Implement `spec_runner_v3.py`
4) Add BlockSlicer improvements
5) Add preprocessor support (optional but recommended):
   - `PreprocessorV3` interface
   - built-in `vue_script_block` preprocessor returning `(script_content, offset)`

### 7.3) Port Existing “v2” Extractors to v3
Start by porting your three examples:
- FastAPI, Vue, NestJS
They become reference implementations.

### 7.4) Port Remaining Extractors
For each extractor:
1. Replace v2 spec + SpecRunner usage with v3.
2. Remove custom signature/metadata/confidence functions where possible.
3. Ensure:
   - stable `signature`
   - stable `symbol_path`
   - explicit gating rules
   - dedupe policy set to at least `(artifact_type, signature)` or `(artifact_type, start_byte, end_byte)`

### 7.5) Add System Tests
Add new tests for SpecRunnerV3:
- gating behaviors (include/exclude, min hits)
- template substitution + transforms
- dedupe and overlap behavior
- anchor pipeline composition (python_decorator pipeline, ts decorator pipeline, brace blocks)

---

## 8) Dedupe + Overlap Defaults (Recommended)

Add to `ExtractorSpecV3.defaults`:
- `dedupe.key_fields = ["artifact_type", "signature"]`
- `dedupe.keep = "highest_confidence"`
- `overlap.mode = "keep_best_by_priority_then_confidence"`

If an extractor expects multiple artifacts with same signature (rare), override per extractor.

---

## 9) Acceptance Criteria (Cursor must satisfy)

Spec v3 implementation is accepted when:

1. All existing extractors still run and produce artifacts (no regressions).
2. The three updated extractors (FastAPI/Vue/NestJS) are **ported to v3** and removed from v2.
3. At least one additional legacy extractor is ported to prove generality (pick a different language than Python).
4. Dedupe is implemented and verified by tests.
5. Overlap policy is implemented and verified by tests.
6. BlockSlicer decorator stack comment handling is implemented or explicitly documented (with test).
7. Docs: README section describing how to author a Spec v3 extractor.

---

## 10) Implementation Notes / Guardrails

- Keep v2 runner around temporarily if other extractors haven’t moved yet.
- Prefer adding `SpecRunnerV3` alongside `SpecRunner` and incrementally migrating.
- Avoid adding third-party dependencies; use stdlib `re`, `fnmatch`, and current `BlockSlicer`.
- Keep artifacts stable: do not change the Artifact schema or helper signatures.

---

## 11) “Do Next” Checklist (Cursor)

- [ ] Add Spec v3 types
- [ ] Add transforms lib
- [ ] Add SpecRunnerV3
- [ ] Add anchor pipeline execution
- [ ] Add dedupe + overlap resolution
- [ ] Add Vue script preprocessor
- [ ] Port FastAPI extractor
- [ ] Port Vue extractor
- [ ] Port NestJS extractor
- [ ] Port 1+ other extractor(s)
- [ ] Add tests for all above
- [ ] Update docs

---

## Appendix A: Minimal Transform Library (Required)

Implement at least:
- `lower`, `upper`, `strip`
- `replace` (args: `old`, `new`)
- `slugify` (safe identifier)
- `path_norm` (convert '/', '{', '}' to '_' etc.)
- `hash8` (stable short hash for long identifiers)

---

## Appendix B: Common Derived Fields (Optional but Useful)

Implement derive functions:
- `content_contains(substr)` within span content
- `exported_class_name_after_decorator` (for TS/JS)
- `path_params` extraction (e.g. `/users/{id}` -> ["id"])
- `http_method_normalized`

---

End of plan.
