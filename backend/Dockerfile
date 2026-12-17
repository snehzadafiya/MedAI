FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME=/srv/cache PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv/backend
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates && rm -rf /var/lib/apt/lists/* \
    && useradd -m -u 10001 medai && mkdir -p /srv/cache /srv/uploads && chown medai:medai /srv/cache /srv/uploads
COPY backend/requirements.txt backend/requirements-base.txt ./
RUN pip install --no-cache-dir "torch>=2.8,<3" --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt
COPY backend/app app
COPY backend/alembic alembic
COPY backend/alembic.ini .
COPY data /srv/data
COPY evaluation /srv/evaluation
USER medai
EXPOSE 8000
CMD ["sh","-c","python -m alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --no-access-log --forwarded-allow-ips='*'"]
