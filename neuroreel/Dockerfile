# NeuroReel AI — Production Docker image (FFmpeg + Python)
FROM python:3.11-slim

# Install FFmpeg (required for video assembly)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy package
COPY . .
# Ensure output dirs exist
RUN mkdir -p output output/temp output/logs

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Default: run dashboard (override for worker)
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "neuroreel.dashboard.app:app", "--host", "0.0.0.0", "--port", "8000"]
