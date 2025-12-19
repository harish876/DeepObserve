"""Configuration for DeepObserve MCP server."""

import os
from typing import Optional


class Config:
    """Configuration settings for the MCP server."""

    RESILIENTDB_BASE_URL: str = os.getenv(
        "RESILIENTDB_BASE_URL",
        "https://dev-crow.resilientdb.com",
    )

    # Server configuration
    SERVER_HOST: str = os.getenv("SERVER_HOST", "0.0.0.0")
    SERVER_PORT: int = int(os.getenv("SERVER_PORT", "3500"))
    SERVER_TRANSPORT: str = os.getenv("SERVER_TRANSPORT", "sse")

    # External MCP server configurations
    PROMETHEUS_MCP_URL: str = os.getenv(
        "PROMETHEUS_MCP_URL",
        "https://resilient-prometheus-mcp-server.fastmcp.app/mcp",
    )
    
    GRAFANA_MCP_URL: str = os.getenv(
        "GRAFANA_MCP_URL",
        "",  # Set this if you have a Grafana MCP server
    )

