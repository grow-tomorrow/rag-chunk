# Contributing

Thanks for contributing to `Rag-Chunk`.

## Setup

### Core library

```bash
cd ragchunk
pip install -e ".[dev]"
pytest
```

### Demo API

```bash
cd ragchunk-demo/apps/api
pip install -r requirements.txt -r requirements-dev.txt
pip install -e ../../../ragchunk
```

### Demo web app

```bash
cd ragchunk-demo/apps/web
npm ci
```

## Development Guidelines

- Keep behavior deterministic where possible.
- Prefer small, targeted pull requests.
- Add or update tests for user-facing behavior changes.
- Update the relevant README when setup or runtime behavior changes.
- Do not commit secrets, `.env` files, or generated runtime data.

## Checks

Before opening a pull request, run the checks relevant to your change:

```bash
cd ragchunk && pytest
cd ragchunk-demo && pytest
cd ragchunk-demo/apps/web && npm run lint && npm run build
```

## Pull Requests

- Describe the motivation, not just the file changes.
- Call out security-sensitive or deployment-affecting changes.
- Include manual test notes when behavior is difficult to cover automatically.
