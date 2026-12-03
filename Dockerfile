FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Render and a VPS both require 0.0.0.0 and $PORT. The filesystem is ephemeral;
# the dedupe file is mounted in docker-compose, not stored in the image.
CMD ["sh", "-c", "uvicorn mvp.api:app --host 0.0.0.0 --port ${PORT:-8000}"]
