# AIRCE demonstration image (demo only, not a production release).
# Serves the prebuilt frontend and the fixture/cassette API on loopback.
# PostgreSQL, TLS termination, identity federation and audit anchoring are
# intentionally absent here; see R05/R06 for release qualification.
FROM python:3.13-slim AS base
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY airce ./airce
COPY evaluation ./evaluation
COPY docs ./docs
COPY frontend/dist ./frontend/dist
ENV AIRCE_MODE=demo AIRCE_PROVIDER=fixture PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/docs')"
CMD ["python", "-m", "uvicorn", "airce.api:app_factory", "--factory", "--host", "127.0.0.1", "--port", "8000"]
