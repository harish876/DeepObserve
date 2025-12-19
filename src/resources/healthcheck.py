"""Healthcheck resource for the MCP server."""

import time
from fastmcp import FastMCP


# TODO: Healthcheck for all other services here as well. Database, Prometheus, ResLens etc

def register_healthcheck_resource(mcp: FastMCP) -> None:
    """Register healthcheck resource with the MCP server.

    Args:
        mcp: The FastMCP server instance
    """

    @mcp.resource("healthcheck://status")
    def healthcheck() -> dict:
        """Healthcheck resource that returns server status.

        Returns:
            Dictionary containing server health status information
        """
        return {
            "status": "healthy",
            "service": "DeepObserve MCP Server",
            "timestamp": time.time(),
            "version": "0.1.0",
        }

