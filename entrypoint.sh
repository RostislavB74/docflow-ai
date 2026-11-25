#!/bin/sh
set -e

if [ "$SERVICE_ROLE" = "worker" ]; then
    echo "Starting Celery Worker..."
    exec celery -A settings worker -l info --concurrency=2
elif [ "$SERVICE_ROLE" = "beat" ]; then
    echo "Starting Celery Beat Scheduler..."
    exec celery -A settings beat -l info
else
    echo "Applying database migrations..."
    python manage.py migrate --noinput
    echo "Initializing storage directories..."
    python manage.py init_workspace

    if [ "$DJANGO_ENV" = "prod" ]; then
        echo "Collecting static files..."
        python manage.py collectstatic --noinput
        exec gunicorn settings.wsgi:application -c gunicorn_config.py
    else
        exec python manage.py runserver 0.0.0.0:8000
    fi
fi
