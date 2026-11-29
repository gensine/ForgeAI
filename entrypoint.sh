#!/bin/bash
set -e

# Start Ollama in background
echo "Starting local Ollama server..."
ollama serve &

# Wait for Ollama to accept connections
for i in {1..30}; do
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "Ollama is ready."
        break
    fi
    echo "Waiting for Ollama..."
    sleep 1
done

# Pull Llama 3 model in background if not present
echo "Ensuring llama3:latest is available..."
ollama pull llama3:latest > /dev/null 2>&1 &

# Start ForgeAI Web Studio
echo "Starting ForgeAI Studio on port 8000..."
exec python -m forgeai.cli ui --port 8000
