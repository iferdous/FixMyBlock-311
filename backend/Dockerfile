# syntax=docker/dockerfile:1
FROM python:3.11-slim AS app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/data/hf_cache

WORKDIR /app

# Install CPU-only PyTorch wheels first so CUDA libraries are never pulled into the image.
COPY requirements.txt ./
RUN grep -E '^(torch|torchvision)==' requirements.txt > /tmp/torch-requirements.txt \
    && pip install --no-deps --constraint requirements.txt \
      --index-url https://download.pytorch.org/whl/cpu -r /tmp/torch-requirements.txt \
    && pip install -r requirements.txt \
    && rm -f /tmp/torch-requirements.txt

# Copy only application code, route tables, and checked-in aggregate evaluation receipts.
# Keep local weights and raw data out of the build context.
COPY backend/ ./backend/
COPY ml/ ./ml/
COPY pipeline/ ./pipeline/
COPY docs/measurements/train-report-2026-12-05.json ./docs/measurements/train-report-2026-12-05.json
COPY docs/measurements/eval-text-2026-12-05.json ./docs/measurements/eval-text-2026-12-05.json

RUN useradd --create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /data/hf_cache /data/pilot \
    && chown -R appuser:appuser /app /data

USER appuser

EXPOSE 8000

CMD ["python", "-B", "-m", "backend.app", "--host", "0.0.0.0"]

# Vercel scratch space is smaller than the public model. Fetch the pinned file in the build.
FROM scratch AS checkpoint
ADD --checksum=sha256:ac4f8c4b88af6d963118cbf40ad93176d092abbedfcb752601ae1866352656e6 \
    https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K/resolve/1a25a446712ba5ee05982a381eed697ef9b435cf/open_clip_model.safetensors \
    /open_clip_model.safetensors

FROM app AS vercel
COPY --from=checkpoint --chmod=0444 /open_clip_model.safetensors /opt/open_clip_model.safetensors
ENV MODEL_PATH=/opt/open_clip_model.safetensors \
    API_PREFIX=/api \
    TRUST_VERCEL_CLIENT_IP=true \
    ALLOWED_ORIGINS=https://fixmyblock-liard.vercel.app \
    CLIP_THREADS=1

FROM app AS standard
