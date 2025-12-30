"""Database tools for the MCP server."""

import requests
from fastmcp import FastMCP
from fastmcp.tools.tool import ToolResult
from mcp.types import TextContent
from mcp_ui_server import create_ui_resource
from src.database.client import ResilientDBClient


def register_database_tools(mcp: FastMCP, db_client: ResilientDBClient) -> None:
    """Register database interaction tools with the MCP server.

    Args:
        mcp: The FastMCP server instance
        db_client: The ResilientDB client instance
    """

    @mcp.tool
    def commit_key_value(key: str, value: str) -> ToolResult:
        """Commit a key-value pair to ResilientDB.

        This tool commits a transaction to ResilientDB with the specified
        key (id) and value. The key is used as the identifier and the value
        is the data to be stored.

        Args:
            key: The key (id) for the transaction
            value: The value to store in the database

        Returns:
            ToolResult with structured response containing the transaction details

        Example:
            commit_key_value(key="user_4", value="user_1")
        """
        try:
            response = db_client.commit_transaction(key, value)
            summary = f"Successfully committed key-value pair (key: {key})"
            return ToolResult(
                content=[TextContent(type="text", text=summary)],
                structured_content={
                    "success": True,
                    "key": key,
                    "value": value,
                    "response": response,
                },
            )
        except Exception as e:
            error_msg = str(e)
            return ToolResult(
                content=[TextContent(type="text", text=f"Error committing transaction: {error_msg}")],
                structured_content={
                    "success": False,
                    "key": key,
                    "value": value,
                    "error": error_msg,
                },
            )

    @mcp.tool
    def get_key_value(key: str) -> ToolResult:
        """Get a value from ResilientDB by its key.

        This tool retrieves a transaction value from ResilientDB using the
        specified key. The key is used to look up the stored value in the database.

        Args:
            key: The key (id) to retrieve from the database

        Returns:
            ToolResult with structured response containing the retrieved value

        Example:
            get_key_value(key="user_4")
        """
        try:
            response = db_client.get_transaction(key)
            # Extract the value from the response
            if isinstance(response, dict):
                value = response.get("value", response)
                summary = f"Retrieved value for key '{key}': {value}"
            else:
                value = response
                summary = f"Retrieved value for key '{key}': {value}"

            return ToolResult(
                content=[TextContent(type="text", text=summary)],
                structured_content={
                    "success": True,
                    "key": key,
                    "value": value,
                    "response": response,
                },
            )
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                summary = f"Key '{key}' not found in the database"
                structured_content = {
                    "success": False,
                    "key": key,
                    "error": "Key not found",
                    "status_code": 404,
                }
            else:
                summary = f"Error retrieving transaction: {e.response.status_code}"
                structured_content = {
                    "success": False,
                    "key": key,
                    "error": e.response.text,
                    "status_code": e.response.status_code,
                }
            return ToolResult(
                content=[TextContent(type="text", text=summary)],
                structured_content=structured_content,
            )
        except Exception as e:
            error_msg = str(e)
            return ToolResult(
                content=[TextContent(type="text", text=f"Error retrieving transaction: {error_msg}")],
                structured_content={
                    "success": False,
                    "key": key,
                    "error": error_msg,
                },
            )

    @mcp.tool
    def trace_request(request_id: str = "", enable_data_table: bool = False, enable_commit_graphs: bool = False) -> ToolResult:
        """Trace a request across the PBFT consensus layer.

        This tool displays a UI resource that allows you to trace a request
        through the PBFT consensus layer using the ResilientDB visualizer.

        Args:
            request_id: Optional request ID to filter the trace view.
                       If not provided, shows the general visualizer.
            enable_data_table: If True, enables the data table view (dataTable=true).
            enable_commit_graphs: If True, enables the commit graphs view (mvt=true).

        Returns:
            ToolResult with a UI resource containing the trace visualizer

        Example:
            trace_request(request_id="tx_12345", enable_data_table=True)
        """
        try:
            visualizer_url = "https://dev-res-view.vercel.app/pages/visualizer"
            
            params = []
            if request_id:
                params.append(f"seq={request_id}")
            if enable_data_table:
                params.append("dataTable=true")
            if enable_commit_graphs:
                params.append("mvt=true")
            
            if params:
                visualizer_url = f"{visualizer_url}?{'&'.join(params)}"
            
            resource_uri = "ui://res_view/visualizer"

            ui_resource = {
                "type": "resource",
                "resource": {
                    "uri": resource_uri,
                    "mimeType": "text/uri-list",
                    "text": visualizer_url,
                },
            }

            summary = "Opening trace visualizer to view request flow through PBFT consensus layer."
            if request_id:
                summary += f" Filtering for request ID: {request_id}"
            if enable_data_table:
                summary += " Data table view enabled."
            if enable_commit_graphs:
                summary += " Commit graphs view enabled."

            return ToolResult(
                content=[
                    TextContent(type="text", text=summary),
                    ui_resource,  # Add the UI resource to content
                ],
                structured_content={
                    "success": True,
                    "resource_uri": visualizer_url,
                    "visualizer_url": resource_uri,
                    "request_id": request_id,
                    "enable_data_table": enable_data_table,
                    "enable_commit_graphs": enable_commit_graphs,
                },
            )
        except Exception as e:
            error_msg = str(e)
            return ToolResult(
                content=[TextContent(type="text", text=f"Error creating trace visualizer: {error_msg}")],
                structured_content={
                    "success": False,
                    "error": error_msg,
                },
            )
