# NeuroReel AI — Production Docker (build from repo root)
# Single stage: slim + ffmpeg, non-root user, healthcheck.
FROM python:3.11-slim

# FFmpeg required for video assembly
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Non-root user for security
RUN useradd --create-home --shell /bin/bash app

WORKDIR /app

COPY neuroreel/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY neuroreel /app/neuroreel

# Output dirs writable by app
RUN mkdir -p /app/neuroreel/output /app/neuroreel/output/temp /app/neuroreel/output/logs \
    && chown -R app:app /app

ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1

EXPOSE 8000

USER app

CMD ["python", "-m", "uvicorn", "neuroreel.dashboard.app:app", "--host", "0.0.0.0", "--port", "8000"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=2 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1
