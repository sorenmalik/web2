#!/bin/sh
set -eu
# Vercel needs a flat requirements file; prevent its copy from drifting.
python3 -c 'from pathlib import Path; assert Path("requirements.txt").read_bytes() == Path("backend/requirements.txt").read_bytes(), "Dependency locks must match"'
# Vercel's Python is externally managed. Keep build dependencies isolated.
build_env=$(mktemp -d /tmp/web2-build.XXXXXX)
trap 'rm -rf "$build_env"' EXIT
python3 -m venv "$build_env"
. "$build_env/bin/activate"
python3 -m pip install --disable-pip-version-check -r backend/requirements.txt
API_BASE_URL="${API_BASE_URL:-/api/}" SITE_URL="https://${VERCEL_PROJECT_PRODUCTION_URL:?Production hostname required}/" npm run build
DJANGO_DEBUG=1 python3 backend/manage.py collectstatic --noinput
cp -R backend/staticfiles dist/static
rm -rf public
cp -R dist public
# Production data is never migrated by preview builds or at request time.
if [ "${VERCEL_ENV:-}" = production ]; then
    python3 backend/manage.py deploy_database
fi
