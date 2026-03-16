# Security Policy

## Supported Scope

Security issues are most relevant for:

- the hosted mode of `ragchunk-demo`
- source ingestion and remote fetch behavior
- dependency and container configuration that affects public deployments

## Reporting

Please do not open a public issue for a suspected vulnerability.

Instead, report the issue privately to the maintainers with:

- a clear description of the problem
- affected files or endpoints
- reproduction steps or proof of concept
- impact assessment if known

## Hardening Expectations

The demo is intended to run in a restricted configuration when exposed publicly:

- explicit CORS origins
- restricted source types and allowed hosts
- no arbitrary local path ingestion
- environment-driven runtime configuration

If you discover a way to bypass those controls, please report it.
