FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY app /app/app
COPY scripts /app/scripts
COPY configs /app/configs
COPY README.md /app/README.md

RUN pip install --upgrade pip && pip install -e .

CMD ["python", "scripts/run_local.py"]
