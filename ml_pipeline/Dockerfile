FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (better caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY ml_pipeline/ ml_pipeline/
COPY run.py .

# Create mount points
RUN mkdir -p data feature_store outputs models_saved

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Default entry point
CMD ["python", "run.py"]
