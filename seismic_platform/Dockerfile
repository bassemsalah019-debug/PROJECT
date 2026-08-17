# SeismicDetect AI — production image (CPU).
# Build from the REPO ROOT so the ML core + checkpoint are in the context:
#   docker build -f seismic_platform/Dockerfile -t seismicdetect-ai .
#   docker run -p 7860:7860 seismicdetect-ai
# For a GPU host, swap the torch install line for a CUDA wheel and run with --gpus all.

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

# Native libs required by scipy / scikit-image / pillow.
RUN apt-get update && apt-get install -y --no-install-recommends \
      libgomp1 libgl1 && rm -rf /var/lib/apt/lists/*

# CPU-only torch first (smaller, no CUDA runtime). Override for GPU deployments.
RUN pip install --no-cache-dir torch==2.12.1 --index-url https://download.pytorch.org/whl/cpu

COPY seismic_platform/requirements.txt /app/seismic_platform/requirements.txt
RUN pip install --no-cache-dir -r /app/seismic_platform/requirements.txt

# --- ML core + promoted checkpoint (inference-only, never modified) ---
COPY src/ /app/src/
COPY seismicfaultnet/core/ /app/seismicfaultnet/core/
COPY seismicfaultnet/config.yaml /app/seismicfaultnet/config.yaml
COPY seismicfaultnet/docs/ /app/seismicfaultnet/docs/
COPY model/model3.json /app/model/model3.json
COPY outputs/checkpoints/best_model.pth /app/outputs/checkpoints/best_model.pth

# --- Real evaluation artifacts surfaced by datasets/results/reports + RAG ---
COPY outputs/figures/ /app/outputs/figures/
COPY outputs/verification/ /app/outputs/verification/
COPY outputs/*.json /app/outputs/
COPY *.md /app/
RUN mkdir -p /app/knowledge   # drop-folder for extra RAG documents (e.g. Thebe)

# --- Approved Stitch frontend (Intelligence OS) + the platform app ---
COPY stitch_seismic_intelligence_os/ /app/stitch_seismic_intelligence_os/
COPY seismic_platform/ /app/seismic_platform/

WORKDIR /app/seismic_platform
ENV PYTHONPATH=/app/seismic_platform \
    HF_HOME=/tmp/hf \
    MPLCONFIGDIR=/tmp/mpl
# HF Spaces run the container as a non-root user; make runtime dirs writable
# (outputs/checkpoints is writable so a private-repo checkpoint can be fetched).
RUN mkdir -p /app/seismic_platform/data /app/knowledge /app/outputs/checkpoints /tmp/hf /tmp/mpl \
    && chmod -R 777 /app/seismic_platform/data /app/knowledge /app/outputs/checkpoints /tmp/hf /tmp/mpl
EXPOSE 7860

# The demo warms up at startup; with no data/ mounted it uses a generated cube.
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:7860/api/health',timeout=4).status==200 else 1)"

CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "7860"]
