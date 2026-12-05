
# Base image
FROM python:3.11-slim

# Working directory
WORKDIR /app

# Install dependencies used by the four API endpoints.
RUN pip install --no-cache-dir fastapi uvicorn python-multipart numpy scipy pillow httpx pytest pytest-cov

# Build from the repository root:
# docker build -f practice1/Dockerfile .
COPY practice1/practice1.py .
COPY practice1/tests ./tests
COPY practice1/pytest.ini .
COPY S1/services ./S1/services
COPY S2/bbb_sunflower_1080p_30fps_normal.mp4 ./S2/bbb_sunflower_1080p_30fps_normal.mp4

# Expose API port
EXPOSE 8000

# Start API
CMD ["uvicorn", "practice1:app", "--host", "0.0.0.0", "--port", "8000"]
