"""DeepObserve MCP Server for ResilientDB Observability."""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from fastmcp import FastMCP
from src.config import Config
from src.database.client import ResilientDBClient
from src.database.tools import register_database_tools
from src.resources.healthcheck import register_healthcheck_resource
from src.mcp_hub.proxy import mount_external_servers


def create_server() -> FastMCP:
    """Create and configure the DeepObserve MCP server.

    Returns:
        Configured FastMCP server instance
    """
    mcp = FastMCP("DeepObserve Server")

    register_healthcheck_resource(mcp)

    db_client = ResilientDBClient(base_url=Config.RESILIENTDB_BASE_URL)
    register_database_tools(mcp, db_client)

    mount_external_servers(mcp)

    # TODO: Register UI tools

    return mcp


# Expose server instance for FastMCP CLI compatibility
mcp = create_server()


if __name__ == "__main__":
    mcp.run(
        transport=Config.SERVER_TRANSPORT,
        host=Config.SERVER_HOST,
        port=Config.SERVER_PORT,
    )

