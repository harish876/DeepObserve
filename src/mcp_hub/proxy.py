"""Proxy external MCP servers using FastMCP proxy functionality."""

from fastmcp import FastMCP
from fastmcp.server.proxy import ProxyClient


def mount_external_servers(mcp: FastMCP) -> None:
    """Mount external MCP servers as proxies on the main server.

    This creates a hub where all external MCP servers are accessible
    through the main server with automatic prefixing.

    Args:
        mcp: The main FastMCP server instance
    """
    from src.config import Config

    # Mount Prometheus MCP server
    try:
        prometheus_proxy = FastMCP.as_proxy(
            ProxyClient(Config.PROMETHEUS_MCP_URL),
            name="Prometheus Proxy"
        )
        mcp.mount(prometheus_proxy, prefix="prometheus")
        print(f"✓ Mounted Prometheus MCP server from {Config.PROMETHEUS_MCP_URL}")
    except Exception as e:
        print(f"⚠ Warning: Could not mount Prometheus MCP server: {e}")

    # Mount Grafana MCP server (if configured)
    grafana_url = getattr(Config, "GRAFANA_MCP_URL", None)
    if grafana_url:
        try:
            grafana_proxy = FastMCP.as_proxy(
                ProxyClient(grafana_url),
                name="Grafana Proxy"
            )
            mcp.mount(grafana_proxy, prefix="grafana")
            print(f"✓ Mounted Grafana MCP server from {grafana_url}")
        except Exception as e:
            print(f"⚠ Warning: Could not mount Grafana MCP server: {e}")

