#!/bin/bash
set -e

API_URL="${API_URL:-http://localhost:8000}"
REPO_URL="${DEMO_REPO:-https://github.com/expressjs/express-hello-world.git}"

echo "=== Ragchunk Demo ==="
echo ""

# 1. Start services
echo "[1/5] Starting services..."
docker compose up -d --build

# 2. Wait for API health
echo "[2/5] Waiting for API to be healthy..."
for i in {1..30}; do
    if curl -s "$API_URL/health" | grep -q "healthy"; then
        echo "      API is ready!"
        break
    fi
    [ $i -eq 30 ] && { echo "ERROR: API failed to start"; exit 1; }
    sleep 1
done

# 3. Submit ingest job
echo "[3/5] Submitting ingest job for: $REPO_URL"
RESPONSE=$(curl -s -X POST "$API_URL/ingest/jobs" \
    -H "Content-Type: application/json" \
    -d "{\"source_type\":\"git\",\"source_location\":\"$REPO_URL\"}")
JOB_ID=$(echo "$RESPONSE" | jq -r '.job_id')
echo "      Job ID: $JOB_ID"

# 4. Poll until complete
echo "[4/5] Waiting for job to complete..."
while true; do
    STATUS_RESPONSE=$(curl -s "$API_URL/ingest/jobs/$JOB_ID")
    STATUS=$(echo "$STATUS_RESPONSE" | jq -r '.status')
    STAGE=$(echo "$STATUS_RESPONSE" | jq -r '.progress.stage // "pending"')
    
    echo "      Status: $STATUS (stage: $STAGE)"
    
    [ "$STATUS" = "completed" ] && break
    [ "$STATUS" = "failed" ] && {
        echo "ERROR: Job failed"
        echo "$STATUS_RESPONSE" | jq '.error, .logs[-3:]'
        exit 1
    }
    sleep 3
done

# 5. Show results
echo "[5/5] Job completed! Fetching results..."
echo ""
echo "=== Job Details ==="
curl -s "$API_URL/ingest/jobs/$JOB_ID" | jq '.'

echo ""
echo "=== Available Collections ==="
curl -s "$API_URL/search/collections" | jq '.'

echo ""
echo "Demo complete! View the web UI at http://localhost:3000"
