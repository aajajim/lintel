FROM python:3.13-slim AS build
RUN pip install --no-cache-dir uv==0.11.32
WORKDIR /srv
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-cache --python /usr/local/bin/python3

FROM python:3.13-slim
WORKDIR /srv
COPY --from=build /srv/.venv .venv
COPY backend/alembic.ini ./
COPY backend/migrations migrations
COPY backend/app app
ARG APP_VERSION
ENV APP_VERSION=${APP_VERSION} PATH=/srv/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 10001
EXPOSE 8000
CMD ["uvicorn", "--factory", "app.main:start", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
