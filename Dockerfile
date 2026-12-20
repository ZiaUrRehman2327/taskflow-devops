# ---- TaskFlow container image ----
# Small official Python base image (Debian slim) keeps the image light,
# which matters on the Azure Free F1 plan (slow image pull, 1 GB storage).
FROM python:3.12-slim

# Version label baked in at build time by the CI/CD pipeline (git commit / build number)
ARG APP_VERSION=local

# Image metadata (shown by `docker inspect` and on Docker Hub)
LABEL org.opencontainers.image.title="TaskFlow" \
      org.opencontainers.image.description="Team task management app - Cloud Computing DevOps project" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000 \
    APP_ENV=production \
    APP_VERSION=${APP_VERSION} \
    DB_PATH=/tmp/taskflow.db

WORKDIR /app

# Install dependencies first so Docker can cache this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY app.py .
COPY templates/ templates/
COPY static/ static/

# Run as a non-root user (security best practice)
RUN useradd --create-home appuser
USER appuser

EXPOSE 5000

# Local Docker health status (docker ps shows healthy/unhealthy)
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,os; urllib.request.urlopen('http://localhost:%s/health' % os.environ.get('PORT','5000'))" || exit 1

# Production web server (gunicorn), listening on all interfaces
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT} --workers 2 --access-logfile - app:app"]
