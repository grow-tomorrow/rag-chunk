FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/
COPY tests/ ./tests/

# Install the package
RUN pip install --no-cache-dir -e ".[embed,parquet]"

# Set entrypoint to ragchunk CLI
ENTRYPOINT ["ragchunk"]

