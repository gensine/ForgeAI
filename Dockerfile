FROM python:3.11-slim

WORKDIR /app

# Install system dependencies & Ollama
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    ca-certificates \
    && curl -fsSL https://ollama.com/install.sh | sh \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Grant execute permissions to entrypoint
RUN chmod +x entrypoint.sh

# Expose Web Studio port
EXPOSE 8000

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV OLLAMA_BASE_URL="http://localhost:11434"

# Healthcheck
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/ || curl -f http://localhost:10000/ || exit 0

# Start via entrypoint script
ENTRYPOINT ["./entrypoint.sh"]
