# ragchunk

A Python library for deterministic RAG (Retrieval-Augmented Generation) ingestion and artifact pooling. `ragchunk` focuses on deterministic chunk formation and higher-level aggregation without vector database dependencies.

## Features

- **Deterministic chunking**: Reproducible chunk boundaries across runs
- **Structure-aware chunking**: Preserves markdown code fences and JSON structure
- **AST-based semantic extraction**: Extract semantic artifacts (routes, components, hooks, schemas) from JS/TS/TSX files
- **Symbol signature-based IDs**: Stable artifact IDs across formatting changes
- **Artifact-level pooling**: Aggregate chunk embeddings into artifact vectors with full provenance
- **Records-only architecture**: Output to JSONL/Parquet, no vector DB dependencies
- **Pure functions**: Each stage is independently testable with no hidden state
- **Semantic profiles**: Repo-aware configuration for artifact types and atomicity

## Installation

```bash
pip install ragchunk
```

For embedding support:
```bash
pip install ragchunk[embed]
```

For AST extraction (tree-sitter):
```bash
pip install ragchunk[ast]
```

For Parquet output:
```bash
pip install ragchunk[parquet]
```

## Quick Start

```bash
# Ingest source files into chunk records
ragchunk ingest --config ragchunk.yaml --source ./repo --out ./out/records.jsonl

# Add embeddings to chunk records
ragchunk embed --config ragchunk.yaml --in ./out/records.jsonl --out ./out/records_embedded.jsonl

# Pool chunk embeddings into artifact records
ragchunk pool --config ragchunk.yaml --in ./out/records_embedded.jsonl --out ./out/records_pooled.jsonl

# Run evaluations
ragchunk eval --config ragchunk.yaml --dataset ./eval/golden.yaml --records ./out/records_pooled.jsonl
```

### Python API Quick Start

```python
from ragchunk import RagchunkConfig, SourceRef
from ragchunk.chunk.token_budget import TokenBudgetChunker
from ragchunk.core.pipeline import artifacts_to_chunks, chunks_to_records
from ragchunk.extract.filesystem import FilesystemExtractor

config = RagchunkConfig()
extractor = FilesystemExtractor(ignore_config=config.ignore, ast_config=config.ast)
artifacts = list(extractor.extract(SourceRef(path="./repo")))
chunks = list(artifacts_to_chunks(artifacts, TokenBudgetChunker(config.chunker)))
records = chunks_to_records(chunks, config)
```

## Design Principles

1. **Deterministic IDs**: Same inputs produce identical IDs across runs
2. **No vector DB dependencies**: Core library outputs records only
3. **Pure stages**: Each pipeline stage is independently testable
4. **Structure preservation**: Chunking respects code fences and JSON boundaries
5. **Full provenance**: Artifact records track all contributing chunk records
6. **AST extraction**: Optional semantic extraction with configurable fallback

## AST-Based Semantic Extraction

ragchunk supports AST-based semantic extraction for JavaScript/TypeScript repositories:

- **Express routes**: Extract route registrations with method, path, and handler
- **React components**: Extract exported components with props signatures
- **React hooks**: Extract custom hooks (use* functions)
- **Schema definitions**: Extract Zod, Joi, and TypeBox schemas

### Enabling AST Extraction

AST extraction is enabled by default but requires optional dependencies:

```bash
pip install ragchunk[ast]
```

By default, missing tree-sitter dependencies disable AST extraction for that run.
You can opt into fallback behavior with `ast.fallback_mode` in `ragchunk.yaml`.

### Semantic Profiles

Generate a semantic profile for your repository:

```bash
ragchunk profile init --repo-type api-ts
# or
ragchunk profile init --repo-type react
```

This creates `.rag/semantic-profile.yaml` with artifact definitions and atomicity rules.

### Determinism

AST artifacts use symbol signature-based IDs for stability across formatting changes:
- Strong signatures (e.g., `GET:/api/users:handler`) produce stable IDs
- Weak signatures fall back to offset-based hashing
- All metadata (parser_kind, grammar_version, extractor_version) is preserved

## License

MIT License - see [LICENSE](LICENSE) file for details.

