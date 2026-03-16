# ragchunk Documentation

Welcome to the ragchunk documentation.

## Overview

ragchunk is a Python library for deterministic RAG (Retrieval-Augmented Generation) ingestion and artifact pooling.

## Quick Start

```bash
# Install
pip install ragchunk

# Ingest source files
ragchunk ingest --source ./repo --out ./records.jsonl

# Add embeddings
ragchunk embed --in ./records.jsonl --out ./records_embedded.jsonl

# Pool to artifacts
ragchunk pool --in ./records_embedded.jsonl --out ./records_pooled.jsonl
```

## Features

- Deterministic chunking
- Structure-aware chunking (Markdown, JSON)
- Artifact-level pooling
- Records-only architecture

## AST Extraction

ragchunk supports AST-based semantic extraction for JavaScript/TypeScript files. See [AST Extraction Guide](ast-extraction.md) for details.

## API Reference

See the [API Reference](api/index.md) for detailed documentation.

