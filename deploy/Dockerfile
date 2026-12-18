FROM node:24-alpine AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    ONNX_DIR=/srv/minilm STORE_PDFS_IN_DB=true CPU_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    TOKENIZERS_PARALLELISM=false MAX_UPLOAD_SIZE_MB=4 BATCH_SIZE=1 \
    STATIC_DIR=/srv/ui COOKIE_SECURE=true \
    PGSSLROOTCERT=/etc/ssl/certs/ca-certificates.crt
WORKDIR /srv/backend
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 10001 medai
COPY backend/requirements-base.txt backend/requirements-cloud.txt ./
RUN pip install --no-cache-dir -r requirements-cloud.txt
COPY deploy/model.py /srv/model.py
RUN python /srv/model.py
COPY backend/app app
COPY backend/alembic alembic
COPY backend/alembic.ini ./
COPY data /srv/data
COPY --from=ui /ui/dist /srv/ui
COPY deploy/start.py ./start.py
USER medai
EXPOSE 10000
CMD ["python", "start.py"]
