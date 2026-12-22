# Base image
FROM python:3.11-slim

# No .pyc files inside the container and logs printed immediately
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Working directory
WORKDIR /app

# Non-root user (owns /app so pytest/coverage can write their files)
RUN useradd --create-home appuser && chown appuser:appuser /app

# Install the API and test dependencies first so this layer is cached
COPY practice1/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Build from the repository root:
# docker build -f practice1/Dockerfile .
# Copy the code last: it is what changes most often
COPY S1/services ./S1/services
COPY practice1/api ./api
COPY practice1/pytest.ini .
COPY practice1/tests ./tests
COPY practice1/static ./static
COPY practice1/practice1.py .

# HLS bundles served by /video/hls live here (compose mounts a named volume)
RUN mkdir -p /app/streams && chown appuser:appuser /app/streams

USER appuser

# Expose API port
EXPOSE 8000

# Start API
CMD ["uvicorn", "practice1:app", "--host", "0.0.0.0", "--port", "8000"]
