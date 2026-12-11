FROM ghcr.io/astral-sh/uv:0.13.14 AS uv
FROM python:3.14.7-slim
COPY --from=uv /uv /usr/local/bin/uv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UV_NO_CACHE=1 PATH="/app/.venv/bin:$PATH"
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev && useradd --create-home appuser
USER appuser
CMD ["uvicorn", "smartprocess.main:app", "--host", "0.0.0.0", "--port", "8000"]
