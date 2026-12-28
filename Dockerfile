# FILE_BUILD: bld-20261228T1622Z-5e8d3b2a | Dockerfile
FROM python:3.12-alpine

RUN apk add --no-cache tzdata \
    && pip install --no-cache-dir cryptography

WORKDIR /app
COPY src/ /app/src/

ENV PYTHONPATH=/app/src \
    SUPERADMIN_HOST=0.0.0.0 \
    SUPERADMIN_PORT=8101 \
    SUPERADMIN_DB_PATH=/data/superadmin.db \
    POLL_INTERVAL_SEC=300

VOLUME ["/data"]
EXPOSE 8101

CMD ["python3", "/app/src/runner.py"]
# BUILD_END: bld-20261228T1622Z-5e8d3b2a | Dockerfile | install cryptography via pip for python3.12-alpine
