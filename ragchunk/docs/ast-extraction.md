# AST-Based Semantic Extraction

ragchunk supports AST-based semantic extraction for JavaScript/TypeScript repositories, allowing you to extract semantic artifacts like routes, components, hooks, and schemas.

## Overview

AST extraction uses tree-sitter (optional) to parse JS/TS/TSX files and extract semantic artifacts. These artifacts are more stable across formatting changes than text-based chunks because they use symbol signatures for ID generation.

## Installation

Install AST extraction support:

```bash
pip install ragchunk[ast]
```

This installs `tree-sitter` and `tree-sitter-languages` as optional dependencies.

## How It Works

1. **Parser Selection**: ragchunk tries to use tree-sitter if available. If not, it falls back based on configuration:
   - `disable`: Skip AST extraction (default)
   - `regex`: Use regex-based pattern matching
   - `text_only`: Use text extraction with metadata

2. **Artifact Extraction**: Registered extractors scan files for semantic patterns:
   - Express routes: `app.get('/path', handler)`
   - React components: `export function Component() {}`
   - React hooks: `export function useHook() {}`
   - Schema definitions: `export const Schema = z.object({...})`

3. **ID Generation**: AST artifacts use symbol signatures for stable IDs:
   - Strong signatures: `GET:/api/users:handler` → stable across formatting
   - Weak signatures: Fall back to offset-based hashing

4. **Chunking**: AST artifacts are kept atomic by default, with token safety checks.

## Configuration

Enable AST extraction in your config:

```yaml
ast:
  enabled: true
  fallback_mode: "disable"  # or "regex", "text_only"
  artifact_priority: "both"  # or "ast_only", "text_only"
```

## Semantic Profiles

Semantic profiles define artifact types and their properties for your repository:

```yaml
repo_type: api-ts
artifacts:
  - artifact_type: express_route
    atomic: true
    boost: 2.0
    file_patterns:
      - "**/routes/**"
      - "**/*route*.ts"
```

Generate a profile:

```bash
ragchunk profile init --repo-type api-ts
```

## Adding a New Extractor

1. Create a new extractor class implementing `ASTArtifactExtractor`:

```python
from ragchunk.extract.ast.base import ASTArtifactExtractor
from ragchunk.core.types import Artifact, SourceRef

class MyExtractor(ASTArtifactExtractor):
    def extract_from_file(self, source_ref, file_path, content, parser_metadata):
        # Extract artifacts
        yield Artifact(...)
    
    def get_artifact_types(self):
        return ["my_artifact_type"]
    
    def get_extractor_version(self):
        return "1.0.0"
    
    def supports_file(self, file_path, content):
        return file_path.endswith(".myext")
```

2. Register it:

```python
from ragchunk.extract.ast.registry import ast_extractor_registry
ast_extractor_registry.register("my_extractor", MyExtractor)
```

## Determinism

AST extraction maintains determinism through:

- **Symbol signatures**: Stable across formatting changes
- **Version tracking**: `extractor_version`, `grammar_version`, `parser_kind` in metadata
- **Stable ordering**: Records sorted by `(artifact_type, file_path, start_line, end_line, signature)`
- **Fallback handling**: Syntax errors don't crash ingestion

## Migration Notes

Existing users can enable AST extraction without breaking prior outputs:

1. AST extraction is opt-in via config (enabled by default but requires dependencies)
2. Text artifacts continue to be extracted alongside AST artifacts (unless `artifact_priority: "ast_only"`)
3. Existing artifact IDs remain unchanged
4. New AST artifacts get new IDs using the `ast_artifact_id()` function

To migrate:
1. Install `ragchunk[ast]`
2. Run `ragchunk profile init` to generate a semantic profile
3. Re-run `ragchunk ingest` to extract AST artifacts
4. Existing text artifacts remain unchanged

