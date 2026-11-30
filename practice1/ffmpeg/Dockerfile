FROM ubuntu:24.04

# Install FFmpeg
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

# Default command
CMD ["ffmpeg", "-version"]
