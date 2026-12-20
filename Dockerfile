FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CAMUNDA_ENGINE_MODE=embedded \
    CAMUNDA_JOBS_DIR=/tmp/spec2rtl_jobs \
    CAMUNDA_RUNS_DIR=/tmp/spec2rtl_runs \
    PORT=7860 \
    MAX_CONCURRENT_JOBS=4

RUN apt-get update && apt-get install -y --no-install-recommends \
        iverilog \
        yosys \
        nodejs \
        npm \
        ca-certificates \
    && npm install -g netlistsvg \
    && npm cache clean --force \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
WORKDIR /home/user/app

COPY --chown=user:user camunda_web/requirements_saas.txt ./camunda_web/requirements_saas.txt
RUN pip install --no-cache-dir -r ./camunda_web/requirements_saas.txt

COPY --chown=user:user agent/ ./agent/
COPY --chown=user:user camunda_web/ ./camunda_web/
COPY --chown=user:user knowledge_base/ ./knowledge_base/
COPY --chown=user:user training/artifacts/semantic_rag_meta.json ./training/artifacts/semantic_rag_meta.json
COPY --chown=user:user training/artifacts/semantic_rag_vecs.bin ./training/artifacts/semantic_rag_vecs.bin

RUN mkdir -p /tmp/spec2rtl_jobs /tmp/spec2rtl_runs && chown -R user:user /tmp/spec2rtl_jobs /tmp/spec2rtl_runs /home/user/app

USER user
EXPOSE 7860

CMD ["sh", "-c", "uvicorn camunda_web.app:app --host 0.0.0.0 --port ${PORT:-7860}"]