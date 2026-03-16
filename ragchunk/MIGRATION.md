# Migration Guide: AST-Based Semantic Extraction

This guide explains how to enable AST-based semantic extraction in ragchunk without breaking existing workflows.

## Overview

AST extraction is an **opt-in feature** that adds semantic artifact extraction for JavaScript/TypeScript files. It does not change existing behavior for text-based extraction.

## Backward Compatibility

- ✅ Existing text artifacts continue to be extracted
- ✅ Existing artifact IDs remain unchanged
- ✅ Existing workflows work without changes
- ✅ AST extraction requires explicit dependency installation

## Enabling AST Extraction

### Step 1: Install Dependencies

```bash
pip install ragchunk[ast]
```

This installs:
- `tree-sitter>=0.20.0`
- `tree-sitter-languages>=1.0.0`

### Step 2: Generate Semantic Profile (Optional)

Generate a semantic profile for your repository:

```bash
ragchunk profile init --repo-type api-ts
# or
ragchunk profile init --repo-type react
# or
ragchunk profile init --repo-type mixed
```

This creates `.rag/semantic-profile.yaml` in your repository root.

### Step 3: Configure (Optional)

AST extraction is enabled by default. To customize, add to your `ragchunk.yaml`:

```yaml
ast:
  enabled: true
  fallback_mode: "disable"  # Options: "disable", "regex", "text_only"
  artifact_priority: "both"  # Options: "both", "ast_only", "text_only"
```

### Step 4: Re-run Ingestion

```bash
ragchunk ingest --source ./repo --out ./records.jsonl
```

You'll now get:
- Text artifacts (existing behavior)
- AST artifacts (new, for JS/TS/TSX files)

## What Changes

### New Artifact Types

AST extraction adds new artifact types:
- `express_route`: Express route registrations
- `component`: React components
- `hook`: React hooks
- `schema_definition`: Schema definitions (Zod, Joi, TypeBox)

### New Metadata Fields

AST artifacts include additional metadata:
- `parser_kind`: "tree-sitter", "fallback", or "text"
- `grammar_version`: Tree-sitter grammar version
- `extractor_version`: Extractor version
- `signature`: Symbol signature for stable IDs
- `signature_quality`: "strong" or "weak"
- `start_line`, `end_line`: Line offsets
- `start_byte`, `end_byte`: Byte offsets

### ID Generation

AST artifacts use `ast_artifact_id()` which includes symbol signatures:
- Strong signatures: Stable across formatting changes
- Weak signatures: Fall back to offset-based hashing

Text artifacts continue to use `artifact_id()` (unchanged).

## Disabling AST Extraction

To disable AST extraction:

```yaml
ast:
  enabled: false
```

Or simply don't install `ragchunk[ast]` - the library will skip AST extraction gracefully.

## Troubleshooting

### Tree-sitter Not Available

If tree-sitter is not installed:
- AST extraction is skipped (if `fallback_mode: "disable"`)
- Falls back to regex (if `fallback_mode: "regex"`)
- Falls back to text (if `fallback_mode: "text_only"`)

### Syntax Errors

Files with syntax errors:
- Don't crash ingestion
- Fall back to text extraction
- Include `fallback_reason` in metadata

### Performance

AST extraction adds overhead:
- Tree-sitter parsing is slower than text extraction
- Consider using `artifact_priority: "ast_only"` to skip text artifacts for JS/TS files
- Or use file patterns to limit AST extraction scope

## Example Workflow

```bash
# 1. Install AST support
pip install ragchunk[ast]

# 2. Generate profile
ragchunk profile init --repo-type api-ts

# 3. Ingest with AST extraction
ragchunk ingest --source ./api --out ./records.jsonl

# 4. Embed
ragchunk embed --in ./records.jsonl --out ./records_embedded.jsonl

# 5. Pool
ragchunk pool --in ./records_embedded.jsonl --out ./records_pooled.jsonl
```

## Verification

Check that AST artifacts are being extracted:

```bash
# Count AST artifacts
grep '"parser_kind"' records.jsonl | wc -l

# List artifact types
grep '"artifact_type"' records.jsonl | sort | uniq
```

You should see both `"file"` (text) and AST artifact types like `"express_route"`, `"component"`, etc.

