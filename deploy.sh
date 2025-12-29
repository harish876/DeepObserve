#!/bin/bash
# Quick deployment script for DeepObserve MCP Server

set -e

echo "🚀 Deploying DeepObserve MCP Server..."

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ Error: uv is not installed. Please install it first:"
    echo "   curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    uv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source .venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
uv pip install -e .

# Check if fastmcp CLI is available
if command -v fastmcp &> /dev/null; then
    echo "✅ Using FastMCP CLI..."
    fastmcp run
else
    echo "✅ Using Python directly..."
    python server.py
fi




