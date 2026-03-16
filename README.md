# Rag-Chunk

Monorepo for the `ragchunk` Python library and the `ragchunk-demo` full-stack demo.

## Projects

### `ragchunk/`

Deterministic RAG ingestion and artifact pooling for code and document sources.

- Python package with CLI and library entry points
- Outputs records-first artifacts instead of coupling the core library to a vector database
- Intended for developers embedding the pipeline into their own indexing or retrieval systems

Start here: [`ragchunk/README.md`](ragchunk/README.md)

### `ragchunk-demo/`

Full-stack FastAPI + Next.js demo that exercises the `ragchunk` pipeline end to end.

- Ingests sources, embeds records, pools artifact vectors, and indexes them for search
- Ships with local-development presets and a safer hosted mode for public deployment
- Intended as a demo app, not a general-purpose multi-tenant ingestion service

Start here: [`ragchunk-demo/README.md`](ragchunk-demo/README.md)

## Repository Status

This repository is suitable for public source release. The demo also supports a safer hosted mode, but some source-ingest behaviors are intentionally more restricted outside local development.

Use local mode when you want:

- local filesystem fixture presets
- unrestricted development workflows
- repo hacking with direct source access

Use hosted mode when you want:

- environment-driven CORS and runtime configuration
- restricted ingest source types and host allowlists
- reproducible container behavior

## Quick Start

### Library

```bash
cd ragchunk
pip install -e ".[dev]"
pytest
```

### Demo

```bash
cd ragchunk-demo
cp .env.example .env
docker compose up --build
```

Then open `http://localhost:3000`.

## Safety Notes

- The demo is designed for evaluation and exploration, not untrusted multi-tenant ingestion.
- Hosted mode should be enabled before exposing the API publicly.
- Local-only presets and arbitrary local path ingest are disabled in hosted mode.

## License

MIT. See [`LICENSE`](LICENSE).
