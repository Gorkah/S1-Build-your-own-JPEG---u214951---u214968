FROM python:3.11-slim

# Install FFmpeg and run the tiny HTTP adapter.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY practice1/ffmpeg/server.py /server.py

EXPOSE 8081

CMD ["python", "/server.py"]
