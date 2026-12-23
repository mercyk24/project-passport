FROM node:24-slim AS interface
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.14-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
# Mounted repositories belong to a host user, so Git's ownership check cannot pass here.
# Only folders the operator mounts are visible, and PASSPORT_ALLOWED_ROOTS limits them further.
RUN git config --system --add safe.directory '*'
WORKDIR /app
COPY backend/pyproject.toml ./
COPY backend/project_passport ./project_passport
COPY --from=interface /build/dist ./project_passport/static
RUN pip install --no-cache-dir . && rm -rf /app/* \
    && useradd --create-home --uid 10001 passport && mkdir /data /repos && chown passport /data
USER passport
WORKDIR /home/passport
# The server must listen on all container addresses. Publish the port to 127.0.0.1 only: there is no sign-in.
ENV PASSPORT_DATA_DIR=/data PASSPORT_ALLOWED_ROOTS=/repos PASSPORT_HOST=0.0.0.0 PASSPORT_ALLOW_REMOTE_BIND=1
VOLUME /data
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8765/api/v1/health', timeout=4)"]
CMD ["project-passport", "--no-browser"]
