# FILE_BUILD: bld-20261226T1550Z-7d4a2e1c | Dockerfile
FROM python:3.12-alpine

RUN apk add --no-cache tzdata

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
# BUILD_END: bld-20261226T1550Z-7d4a2e1c | Dockerfile | initial Dockerfile for climate-superadmin
