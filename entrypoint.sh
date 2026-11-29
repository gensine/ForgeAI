#!/bin/bash
set -e

PORT_NUM=${PORT:-8000}

# Start Ollama in background if installed
if command -v ollama >/dev/null 2>&1; then
    echo "Starting background Ollama server..."
    ollama serve &
    
    # Wait up to 10 seconds for Ollama
    for i in {1..10}; do
        if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
            echo "Ollama is ready."
            break
        fi
        sleep 1
    done
fi

# Start ForgeAI Web Studio binding to Render's assigned PORT
echo "Starting ForgeAI Studio on port $PORT_NUM..."
exec python -m forgeai.cli ui --port "$PORT_NUM"
