# API Reference

## Core Types

### SourceRef

Identifies the origin of an artifact.

### Artifact

Semantic container for content.

### Chunk

A span of artifact content with structural guards.

### Record

Output record (chunk or artifact level).

## Extractors

### FilesystemExtractor

Extract artifacts from filesystem with ignore rules.

## Chunkers

### TokenBudgetChunker

Chunker that respects token budgets.

### MarkdownFenceChunker

Chunker that preserves markdown code fences.

### JsonAtomicChunker

Chunker that preserves JSON structure.

## Embedding Providers

### NoopEmbeddingProvider

Deterministic no-op provider for testing.

### SentenceTransformersProvider

Provider using sentence-transformers.

## Pooling Strategies

### ArtifactMeanPooling

Mean pooling of chunk embeddings.

### WeightedPooling

Weighted pooling of chunk embeddings.

## AST Extraction

### ASTArtifactExtractor

Base interface for AST-based extractors.

### ExpressRouteExtractor

Extract Express route registrations.

### ReactExtractor

Extract React components and hooks.

### SchemaExtractor

Extract schema definitions (Zod, Joi, TypeBox).

### TreeSitterParser

Tree-sitter parser wrapper (optional).

### ASTExtractor

Orchestrates AST extraction for files.

