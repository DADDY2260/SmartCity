#!/bin/bash
# Startup script for Render deployment
# This script ensures proper setup before starting the application

echo "🚀 Starting SmartCity Application on Render..."

# Navigate to enhanced_interface directory
cd enhanced_interface || exit 1

# Check if PORT is set (Render sets this automatically)
if [ -z "$PORT" ]; then
    echo "⚠️  Warning: PORT not set, using default 8000"
    export PORT=8000
fi

echo "📡 Starting server on port $PORT"

# Start the FastAPI application
exec uvicorn main:app --host 0.0.0.0 --port "$PORT" --workers 1

