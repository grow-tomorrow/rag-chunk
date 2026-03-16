#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

API_URL="${API_URL:-http://localhost:8000}"
WEB_URL="${WEB_URL:-http://localhost:3000}"
DEMO_REPO="${DEMO_REPO:-https://github.com/octocat/Hello-World.git}"
SMOKE_QUERY="${SMOKE_QUERY:-hello world}"
MAX_HEALTH_ATTEMPTS="${MAX_HEALTH_ATTEMPTS:-60}"
MAX_JOB_ATTEMPTS="${MAX_JOB_ATTEMPTS:-120}"

cd "${PROJECT_DIR}"

cleanup() {
  docker compose down -v --remove-orphans
}

trap cleanup EXIT

echo "=== Ragchunk Hosted Smoke Test ==="
echo "[1/7] Preparing environment file..."
cp .env.example .env

echo "[2/7] Starting demo stack..."
docker compose up -d --build

echo "[3/7] Waiting for API and web health..."
for i in $(seq 1 "${MAX_HEALTH_ATTEMPTS}"); do
  api_ready=0
  web_ready=0

  if curl -fsS "${API_URL}/health" >/dev/null 2>&1; then
    api_ready=1
  fi

  if curl -fsS "${WEB_URL}" >/dev/null 2>&1; then
    web_ready=1
  fi

  if [[ "${api_ready}" -eq 1 && "${web_ready}" -eq 1 ]]; then
    echo "      Services are healthy."
    break
  fi

  if [[ "${i}" -eq "${MAX_HEALTH_ATTEMPTS}" ]]; then
    echo "ERROR: Services did not become healthy in time."
    exit 1
  fi

  sleep 2
done

echo "[4/7] Creating hosted-mode ingest job..."
JOB_RESPONSE="$(curl -fsS -X POST "${API_URL}/ingest/jobs" \
  -H "Content-Type: application/json" \
  -d "$(python3 - <<'PY'
import json
print(json.dumps({
    "source_type": "git",
    "source_location": "${DEMO_REPO}",
    "auto_index": True,
    "config_overrides": {
        "embed": {"provider": "noop"}
    }
}))
PY
  )")"

JOB_ID="$(printf '%s' "${JOB_RESPONSE}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["job_id"])')"
echo "      Job ID: ${JOB_ID}"

echo "[5/7] Waiting for ingest job to complete..."
COLLECTION_NAME=""
for i in $(seq 1 "${MAX_JOB_ATTEMPTS}"); do
  STATUS_RESPONSE="$(curl -fsS "${API_URL}/ingest/jobs/${JOB_ID}")"
  STATUS="$(printf '%s' "${STATUS_RESPONSE}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["status"])')"
  STAGE="$(printf '%s' "${STATUS_RESPONSE}" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("progress", {}).get("stage", "pending"))')"
  echo "      Status: ${STATUS} (stage: ${STAGE})"

  if [[ "${STATUS}" == "completed" ]]; then
    COLLECTION_NAME="$(printf '%s' "${STATUS_RESPONSE}" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("collection_name") or "")')"
    break
  fi

  if [[ "${STATUS}" == "failed" ]]; then
    echo "ERROR: Job failed."
    printf '%s\n' "${STATUS_RESPONSE}"
    exit 1
  fi

  if [[ "${i}" -eq "${MAX_JOB_ATTEMPTS}" ]]; then
    echo "ERROR: Job did not finish in time."
    exit 1
  fi

  sleep 5
done

if [[ -z "${COLLECTION_NAME}" ]]; then
  echo "ERROR: Completed job did not produce a collection name."
  exit 1
fi

echo "[6/7] Verifying indexed collection, report, and search..."
COLLECTIONS_RESPONSE="$(curl -fsS "${API_URL}/search/collections")"
printf '%s' "${COLLECTIONS_RESPONSE}" | python3 -c 'import json,sys; data=json.load(sys.stdin); assert data["collections"], "No collections returned"'
printf '%s' "${COLLECTIONS_RESPONSE}" | python3 -c "import json,sys; data=json.load(sys.stdin); assert '${COLLECTION_NAME}' in data['collections'], 'Expected collection missing'"

curl -fsS "${API_URL}/records/${JOB_ID}/report.md" >/dev/null

SEARCH_RESPONSE="$(curl -fsS -X POST "${API_URL}/search/text" \
  -H "Content-Type: application/json" \
  -d "$(python3 - <<PY
import json
print(json.dumps({
    "collection": "${COLLECTION_NAME}",
    "query": "${SMOKE_QUERY}",
    "top_k": 3
}))
PY
  )")"

printf '%s' "${SEARCH_RESPONSE}" | python3 -c 'import json,sys; data=json.load(sys.stdin); assert "results" in data; assert isinstance(data["results"], list)'

echo "[7/7] Smoke test passed."
