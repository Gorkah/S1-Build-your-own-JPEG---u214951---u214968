
# Base image
FROM python:3.11-slim

# Working directory
WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir fastapi uvicorn

# Copy application
COPY practice1.py .

# Expose API port
EXPOSE 8000

# Start API
CMD ["uvicorn", "practice1:app", "--host", "0.0.0.0", "--port", "8000"]
