FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
COPY src/ src/

RUN pip install --upgrade pip setuptools && \
    pip install -e .

RUN mkdir -p src/data/vector_store src/data/wiki_docs

ENV PYTHONPATH=/app/src
ENV UVICORN_RELOAD=false

EXPOSE 8000

CMD ["python", "-m", "app.main"]
