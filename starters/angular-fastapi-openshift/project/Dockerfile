# One image: the screens, built, and the service that serves them.
# tools/image.py builds it and gives the sources named in deploy/company.json.
ARG NODE_IMAGE=docker.io/library/node:24-slim
ARG PYTHON_IMAGE=docker.io/library/python:3.13-slim

FROM ${NODE_IMAGE} AS screens
ARG NPM_REGISTRY=https://registry.npmjs.org/
WORKDIR /srv
COPY frontend/package.json frontend/package-lock.json ./
# A company's own certificate, when there is one, is lent to these steps and stays out of the image.
RUN --mount=type=secret,id=certificates \
    if [ -s /run/secrets/certificates ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/certificates; fi; \
    npm ci --no-audit --no-fund --registry "$NPM_REGISTRY"
COPY frontend/ ./
RUN npm run build

FROM ${PYTHON_IMAGE} AS service
ARG PYTHON_INDEX=https://pypi.org/simple
WORKDIR /srv
COPY backend/pyproject.toml backend/uv.lock ./
# By way of a list, so that a mirror serves the locked files: each is checked by its hash.
RUN --mount=type=secret,id=certificates \
    if [ -s /run/secrets/certificates ]; then \
      export PIP_CERT=/run/secrets/certificates SSL_CERT_FILE=/run/secrets/certificates; fi; \
    pip install --no-cache-dir --index-url "$PYTHON_INDEX" uv==0.11.32 \
 && uv export --frozen --no-dev --quiet --output-file packages.txt \
 && uv venv --python "$(command -v python3)" .venv \
 && uv pip install --python .venv --no-cache --require-hashes --index-url "$PYTHON_INDEX" --requirement packages.txt

FROM ${PYTHON_IMAGE}
WORKDIR /srv
COPY --from=service /srv/.venv .venv
COPY backend/alembic.ini ./
COPY backend/migrations migrations
COPY backend/app app
COPY --from=screens /srv/dist/frontend/browser screens
ARG APP_VERSION=unknown
# Podman would otherwise reuse the line below from the version before.
RUN echo "$APP_VERSION" > version
ENV APP_VERSION=${APP_VERSION} PATH=/srv/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
# Nothing is written to the image, so any user number works. This one is the default.
USER 1001:0
EXPOSE 8000
CMD ["uvicorn", "--factory", "app.web:start", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
