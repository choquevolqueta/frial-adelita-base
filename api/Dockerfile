FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY api/ ./api/
COPY scripts/entrypoint.sh scripts/crear_db_dummy.py ./scripts/
COPY docs/corpus ./docs/corpus/
COPY data/README.md ./data/README.md

RUN sed -i 's/\r$//' /app/scripts/entrypoint.sh \
    && chmod +x /app/scripts/entrypoint.sh \
    && useradd --create-home --uid 10001 app \
    && mkdir -p /app/chroma_db /app/logs /app/data \
    && chown -R app:app /app/chroma_db /app/logs /app/data
USER app

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=5 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud')"

CMD ["/app/scripts/entrypoint.sh"]
