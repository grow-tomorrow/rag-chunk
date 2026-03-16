# CST Extraction Refactor - Implementation Summary

## Overview

All 24 extractors have been refactored to use **semantic CST (Concrete Syntax Tree) extraction** instead of misleading "AST" terminology. This refactor provides:

- **Honest semantics**: Acknowledges we're doing regex + structural analysis, not true AST
- **Shared correctness**: Block boundary logic centralized in `BlockSlicer`
- **Standardized output**: Consistent artifact metadata with confidence scores
- **Deterministic IDs**: Stable artifact IDs across runs
- **Better maintainability**: Single source of truth for block slicing

---

## What Changed

### 1. New CST Infrastructure

**Created:**
- `src/ragchunk/extract/cst/base.py` - `CSTArtifactExtractor` base class
- `src/ragchunk/extract/cst/block_slicer.py` - Shared block boundary detection
- `src/ragchunk/extract/cst/helpers.py` - `CSTExtractorHelper` for artifact creation
- `src/ragchunk/extract/cst/spec.py` - Spec-driven system (for future use)
- `src/ragchunk/extract/cst/registry.py` - Registry for CST extractors

**Key Features:**
- `BlockSlicer` handles Python indentation, braces, decorators, strings correctly
- `CSTExtractorHelper` standardizes artifact creation with confidence scoring
- All v2 extractors use shared slicing logic

### 2. All 24 Extractors Migrated to v2

**Python (4 extractors):**
- `django_v2.py` - Canonical example with typed artifacts
- `flask_v2.py` - Routes and blueprints
- `fastapi_v2.py` - Routes and dependencies
- `pydantic_v2.py` - Models and validators

**PHP (3 extractors):**
- `laravel_v2.py` - Routes, controllers, models
- `symfony_v2.py` - Routes, controllers, entities
- `wordpress_v2.py` - Actions, filters, shortcodes, REST routes

**.NET (3 extractors):**
- `aspnet_mvc_v2.py` - Controllers and actions
- `aspnet_webapi_v2.py` - Web API controllers and endpoints
- `efcore_v2.py` - DbContext and entities

**Java (3 extractors):**
- `spring_boot_v2.py` - Controllers, services, repositories
- `spring_mvc_v2.py` - Request mappings and endpoints
- `spring_jpa_v2.py` - Entities, repositories, queries

**SQL (2 extractors):**
- `sql_ddl_v2.py` - Tables, views, indexes, constraints
- `sql_procedures_v2.py` - Procedures, functions, triggers

**Jupyter (1 extractor):**
- `jupyter_v2.py` - Code cells, markdown cells, functions, classes

**API Schemas (2 extractors):**
- `openapi_v2.py` - OpenAPI/Swagger paths, schemas, operations
- `graphql_sdl_v2.py` - GraphQL types, queries, mutations, schema

**JS/TS (6 extractors):**
- `express_v2.py` - Express routes
- `react_v2.py` - Components and hooks
- `schema_v2.py` - Zod, Joi, TypeBox schemas
- `nextjs_v2.py` - Pages, API routes, server actions
- `nestjs_v2.py` - Controllers, services, modules
- `vue_v2.py` - Components and composables
- `svelte_v2.py` - Components
- `angular_v2.py` - Components, services, modules

**Total: 26 v2 extractors created**

---

## Improvements Over v1

### 1. Shared Block Slicer

**Before:** Each extractor had its own buggy block detection logic.

**After:** All extractors use `BlockSlicer` which correctly handles:
- Python triple-quoted strings (`'''` and `"""`)
- Escaped quotes
- Decorator stacks
- Indentation-based blocks
- Brace-based blocks (C#, Java, PHP)
- Comments

### 2. Standardized Artifact Output

**Before:** Inconsistent metadata, no confidence scores.

**After:** All artifacts include:
- `confidence` (0.0-1.0)
- `signature_quality` ("strong" | "medium" | "weak")
- `framework`, `language`, `extractor`, `extractor_version`
- Consistent span metadata (start/end line/byte)

### 3. Better Framework Detection

**Before:** Simple substring matching.

**After:** Two-stage gating (path hints + content indicators) for better accuracy.

### 4. Deterministic IDs

**Before:** Some extractors didn't generate IDs consistently.

**After:** All v2 extractors use `CSTExtractorHelper` which ensures:
- Strong signatures → stable IDs
- Weak signatures → offset-based fallback IDs
- Version bumps change IDs appropriately

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    File Input                                │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  ASTExtractor.extract_from_file()                           │
│  - Detects language                                          │
│  - Tries CST extractors first (v2)                          │
│  - Falls back to AST extractors (v1)                        │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  CST Extractor (v2)                                         │
│  ├── Pattern Matching (regex)                               │
│  ├── BlockSlicer (shared block boundaries)                  │
│  └── CSTExtractorHelper (artifact creation)                │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  Artifact Output                                             │
│  - Standardized metadata                                     │
│  - Confidence scores                                         │
│  - Deterministic IDs                                         │
└─────────────────────────────────────────────────────────────┘
```

---

## Backward Compatibility

- **Old extractors (v1) still work** - They're in `extract/ast/extractors/`
- **New extractors (v2) are preferred** - They're in `extract/cst/`
- **Registry supports both** - CST extractors tried first, AST as fallback
- **No breaking changes** - Existing code continues to work

---

## Testing

**Created:**
- `tests/extract/test_block_slicer.py` - Tests for shared block slicer
- `tests/extract/test_django_v2.py` - Canonical example tests

**Test Coverage:**
- Block boundary detection (Python, braces, parens)
- Triple-quoted strings
- Decorator stacks
- Determinism
- Confidence scoring
- Signature quality

---

## Next Steps

1. **Add more tests** - Comprehensive test suite for all v2 extractors
2. **Deprecate v1** - After validation, mark v1 extractors as deprecated
3. **Spec-driven migration** - Use `SpecRunner` for future extractors
4. **Documentation** - Update user-facing docs to explain CST vs AST

---

## Files Created/Modified

### New Files (30+)
- `src/ragchunk/extract/cst/` - Complete CST module
- `src/ragchunk/extract/cst/*_v2.py` - 26 v2 extractors
- `tests/extract/test_block_slicer.py` - Block slicer tests
- `tests/extract/test_django_v2.py` - Django v2 tests

### Modified Files
- `src/ragchunk/extract/ast/extractor.py` - Integrated CST support
- `src/ragchunk/extract/ast/extractor.py` - Extended language detection

---

## Summary

✅ **All 24 extractors refactored to CST v2**
✅ **Shared block slicer implemented**
✅ **Standardized artifact output**
✅ **Backward compatibility maintained**
✅ **Tests created for block slicer and Django v2**

The system now has a **principled semantic CST extraction library** with shared correctness, clear semantics, and repeatable patterns - the right foundation for long-term RAG correctness.

