# AIRCE demonstration image (demo only, not a production release).
#
# Multi-stage build: the React workbench is compiled from the committed
# lockfile, then served by the FastAPI backend together with the API.
# No model credentials, no private data and no host databases are baked in.
# PostgreSQL, TLS termination, identity federation and external audit
# anchoring are intentionally absent; see R05/R06 for release qualification.
ARG NODE_VERSION=22.16.0
ARG PYTHON_VERSION=3.13.5

# The workbench bundles recorded evaluation evidence via relative JSON
# imports (../../evaluation/...), so the build stage mirrors that layout.
FROM node:${NODE_VERSION}-slim AS frontend
WORKDIR /build
COPY evaluation ./evaluation
COPY frontend/package.json frontend/package-lock.json ./frontend/
RUN cd frontend && npm ci --no-audit --no-fund
COPY frontend/tsconfig.json frontend/vite.config.ts frontend/index.html ./frontend/
COPY frontend/src ./frontend/src
RUN cd frontend && npm run build

FROM python:${PYTHON_VERSION}-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN useradd --create-home --uid 10001 airce
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY airce ./airce
COPY evaluation ./evaluation
COPY docs ./docs
COPY --from=frontend /build/frontend/dist ./frontend/dist
RUN chown -R airce:airce /app
USER airce
EXPOSE 8000
# NOTE: uvicorn must bind 0.0.0.0 *inside* the container: Docker forwards
# host traffic to the container's eth0 address, which a 127.0.0.1-bound
# socket never receives. Host exposure stays loopback-only because compose
# publishes 127.0.0.1:8000 -> 8000.
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')"
CMD ["python", "-m", "uvicorn", "airce.api:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8000"]
