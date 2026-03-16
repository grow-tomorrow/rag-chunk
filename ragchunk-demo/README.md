# ragchunk-demo

Full-stack demo application for the `ragchunk` library.

It provides:

- source ingestion jobs
- embedding and artifact pooling
- vector indexing and text search
- per-job reports
- optional evaluation runs against user-supplied datasets

## Status

This project is ready to publish as a public demo repository, but it should still be treated as a demo app rather than a general-purpose ingestion service.

There are two operating modes:

- `local`: enables local filesystem presets and unrestricted development workflows
- `hosted`: safer default for public deployment, with environment-driven CORS and restricted source ingest

## Architecture

- Backend: FastAPI API that orchestrates the `ragchunk` pipeline
- Frontend: Next.js app for source selection, job monitoring, and search
- Vector DB: Qdrant by default
- Test backend: in-memory vector adapter for CI and smoke tests

Milvus and Chroma are not implemented yet and should be treated as future work.

## Quick Start

### Docker Compose

Requirements:

- Docker with Compose support
- network access for pulling images and downloading the embedding model on first run

```bash
cp .env.example .env
docker compose up --build
```

Then open `http://localhost:3000`.

### One-command demo

```bash
cp .env.example .env
make demo
```

## Configuration

The demo reads its runtime configuration from environment variables.

Start from [`./.env.example`](.env.example).

| Env Var | Default | Description |
|---------|---------|-------------|
| `RAGCHUNK_RUN_MODE` | `api` | `api` for direct Python calls, `cli` for subprocess execution |
| `RAGCHUNK_DEPLOYMENT_MODE` | `hosted` | `local` for dev-only workflows, `hosted` for safer public deployment |
| `RAGCHUNK_DATA_DIR` | `/app/data` | Runtime storage for jobs, records, and eval outputs |
| `RAGCHUNK_CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated browser origins allowed to call the API |
| `VECTOR_DB_TYPE` | `qdrant` | `qdrant` for the main app, `memory` for tests |
| `QDRANT_URL` | `http://qdrant:6333` | Qdrant endpoint |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Browser-facing API base URL |
| `RAGCHUNK_ALLOWED_SOURCE_TYPES` | `git,url` | Allowed ingest source types in hosted mode |
| `RAGCHUNK_ALLOWED_GIT_HOSTS` | `github.com` | Allowed git hosts in hosted mode |
| `RAGCHUNK_ALLOWED_URL_HOSTS` | `docs.python.org` | Allowed URL hosts in hosted mode |
| `RAGCHUNK_ENABLE_LOCAL_FIXTURES` | `false` | Enables local fixture presets when running in local mode |
| `RAGCHUNK_HTTP_TIMEOUT_SECONDS` | `30` | Timeout for remote URL fetches |
| `RAGCHUNK_MAX_DOWNLOAD_BYTES` | `2097152` | Max size for remote URL ingest |
| `RAGCHUNK_GIT_CLONE_DEPTH` | `1` | Shallow clone depth for git ingest |

## Hosted Mode Notes

Hosted mode is the default because it is safer for public deployment.

In hosted mode:

- local path ingest is disabled
- local fixture presets are hidden
- git and URL ingest are restricted by allowlisted hosts
- CORS origins come from environment configuration

If you need the CST fixture presets, switch to `RAGCHUNK_DEPLOYMENT_MODE=local` and enable `RAGCHUNK_ENABLE_LOCAL_FIXTURES=true`.

## Features

### Auto-indexing jobs

Jobs automatically index pooled records after completion unless disabled.
Collection names can be specified explicitly or generated automatically.

### Text search

Use `POST /search/text` to search with natural language queries.
The API embeds queries server-side using the same provider family used during ingestion.

### Explain retrieval

Search responses include:

- embedding model and dimension
- collection name and top-k
- per-hit score, artifact type, signature, file path, line range, and preview text

### Job reports

Each completed job generates `data/records/{job_id}/report.md` with:

- runtime metadata
- configuration summary
- artifact and language counts
- chunk size distribution
- indexing statistics

### Evaluation

The eval endpoint is available, but no canned eval datasets ship with this repo.
To use it, add your own dataset under `data/eval/{preset}.json` and call `POST /eval/run`.

## API Endpoints

### Ingest

- `POST /ingest/jobs`
- `GET /ingest/jobs/{job_id}`
- `GET /ingest/presets`
- `GET /ingest/capabilities`

### Search

- `POST /search/text`
- `POST /search`
- `GET /search/collections`

### Evaluation

- `POST /eval/run`

### Records

- `GET /records/{record_id}`
- `GET /records/artifacts/{artifact_id}`
- `GET /records/{job_id}/report.md`

## Development

### Backend

```bash
cd apps/api
pip install -r requirements.txt -r requirements-dev.txt
pip install -e ../../../ragchunk
uvicorn src.main:app --reload
```

### Frontend

```bash
cd apps/web
npm ci
npm run dev
```

`npm run dev` is intended for local development only. The Docker image builds and runs the production server.

## Project Structure

```text
ragchunk-demo/
├── apps/
│   ├── api/
│   │   └── src/
│   └── web/
├── tests/
│   ├── fixtures/
│   ├── test_api.py
│   └── test_smoke.py
├── data/
├── docker-compose.yml
└── README.md
```

## License

MIT. See [`../LICENSE`](../LICENSE).