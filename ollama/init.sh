#!/bin/sh
set -e

MODEL="tinyllama:latest"

echo "🚀 Starting Ollama server..."
# Start Ollama in background
ollama serve &

# Function to check if Ollama server is up
wait_for_ollama() {
    echo "⏳ Waiting for Ollama server to be ready..."
    until curl -s http://ollama:11434/v1/models >/dev/null 2>&1; do
        sleep 2
    done
}

wait_for_ollama

# Check if model already exists
if ollama list models | grep -q "$MODEL"; then
    echo "✅ Model $MODEL already exists."
else
    echo "📥 Pulling model: $MODEL"
    ollama pull "$MODEL"
fi

echo "✅ Ollama is ready and model is available."

# Keep container alive
wait
