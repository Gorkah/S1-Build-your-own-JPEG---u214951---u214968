FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install FFmpeg and run the tiny HTTP adapter.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Non-root user (the server only writes temporary files in /tmp)
RUN useradd --create-home appuser

COPY practice1/ffmpeg/server.py /server.py

USER appuser

EXPOSE 8081

CMD ["python", "/server.py"]
