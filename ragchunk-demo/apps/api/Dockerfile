FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RAGCHUNK_FIXTURES_DIR=/app/fixtures

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python dependencies
COPY ragchunk-demo/apps/api/requirements.txt /tmp/requirements.txt
COPY ragchunk/ /tmp/ragchunk/

RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && pip install --no-cache-dir "/tmp/ragchunk[embed]"

# Copy application and demo fixtures
COPY ragchunk-demo/apps/api/src/ ./src/
COPY ragchunk-demo/tests/fixtures/ ./fixtures/

# Expose port
EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]

