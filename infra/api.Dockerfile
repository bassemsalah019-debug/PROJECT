# FaultLens API image (web process only — NO torch, stays light).
# The GPU worker is NOT built here; it runs natively on the host.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# System libraries for WeasyPrint (PDF report generation, used from M3).
RUN apt-get update && apt-get install -y --no-install-recommends \
        libpango-1.0-0 libpangocairo-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 \
        libffi8 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies first (better layer caching), then the package.
COPY apps/api/pyproject.toml /app/apps/api/pyproject.toml
COPY apps/api/faultlens_api /app/apps/api/faultlens_api
COPY apps/api/worker /app/apps/api/worker
RUN pip install /app/apps/api

# In development, compose bind-mounts the repo over /workspace and sets
# PYTHONPATH=/workspace/apps/api, so the live source (and shared storage) win.
WORKDIR /workspace/apps/api

EXPOSE 8000
CMD ["uvicorn", "faultlens_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
