# Use Python 3.11 slim image as base
FROM python:3.11-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Set working directory
WORKDIR /app

# Copy dependency files first for better caching (including README.md needed by pyproject.toml)
COPY pyproject.toml uv.lock README.md ./

# Copy source code needed for editable install
COPY src/ ./src/
COPY server.py ./

# Install dependencies using uv (system-wide installation for Docker)
RUN uv pip install --system -e .

# Expose the server port
EXPOSE 3500

# Set environment variables with defaults
ENV SERVER_HOST=0.0.0.0
ENV SERVER_PORT=3500
ENV SERVER_TRANSPORT=sse
ENV RESILIENTDB_BASE_URL=https://dev-crow.resilientdb.com
ENV PROMETHEUS_MCP_URL=https://resilient-prometheus-mcp-server.fastmcp.app/mcp
ENV GRAFANA_MCP_URL=

# Run the server
CMD ["python", "server.py"]

