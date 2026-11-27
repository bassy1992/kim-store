#!/bin/sh
set -e

cd "$(dirname "$0")/back"
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser --noinput || true
exec gunicorn config.wsgi --bind "0.0.0.0:${PORT}"
