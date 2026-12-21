FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    INQUIRY_ENVIRONMENT=production \
    INQUIRY_HOST=0.0.0.0 \
    INQUIRY_PORT=8000 \
    INQUIRY_DATA_DIR=/data \
    INQUIRY_DATABASE_URL=sqlite:////data/inquiry_radar.db \
    INQUIRY_SEED_ON_STARTUP=true

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./
COPY data ./data
COPY web ./web

RUN pip install --no-cache-dir .

VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3).status == 200 else 1)"

CMD ["inquiry-radar", "serve", "--host", "0.0.0.0", "--port", "8000"]