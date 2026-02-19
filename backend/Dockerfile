# Lightweight image for VPS (API server, no GPU needed)
FROM python:3.10-slim

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=UTC

WORKDIR /app

# Install minimal system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python deps
COPY requirements.vps.txt .
RUN pip install --no-cache-dir -r requirements.vps.txt

# Install production server
RUN pip install --no-cache-dir uvicorn[standard]

# Copy backend code
COPY . .

# Create directories
RUN mkdir -p /app/models /app/outputs /app/temp /app/uploads

# Environment
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV DEVICE=cpu

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
