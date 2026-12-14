# syntax=docker/dockerfile:1
FROM node:24-alpine AS ui
WORKDIR /ui
RUN --mount=type=bind,source=.,target=/source --mount=type=secret,id=build_ca \
    if [ -f /run/secrets/build_ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/build_ca; fi && \
    cp -r /source/package*.json /source/src /source/art /source/work /source/build.mjs \
      /source/icon.svg /source/Soren-Rezaee-CV.pdf /source/second.html . && \
    npm ci --ignore-scripts && API_BASE_URL=/api/ npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app/backend
RUN --mount=type=bind,source=backend,target=/source --mount=type=bind,from=ui,source=/ui/dist,target=/release --mount=type=secret,id=build_ca \
    if [ -f /run/secrets/build_ca ]; then export PIP_CERT=/run/secrets/build_ca; fi && \
    pip install --no-cache-dir -r /source/requirements.txt && \
    useradd --create-home web2 && cp -r /source/. . && cp -r /release /app/dist && \
    chown -R web2:web2 /app/dist /app/backend && mkdir -p var staticfiles && chown web2:web2 var staticfiles && \
    runuser -u web2 -- env DJANGO_DEBUG=1 python manage.py collectstatic --noinput
USER web2
EXPOSE 8008
CMD ["sh", "-c", "python manage.py prepare_database && python manage.py migrate --noinput && python manage.py seed_portfolio && python manage.py seed_owner_link && exec gunicorn --bind 0.0.0.0:${PORT:-8008} --workers ${WEB_CONCURRENCY:-2} --threads 2 --timeout 60 --no-control-socket config.wsgi"]
