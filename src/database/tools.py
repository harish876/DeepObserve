"""Database tools for the MCP server."""

import mcp
import requests
from fastmcp import FastMCP
from fastmcp.tools.tool import ToolResult
from mcp.types import TextContent
from mcp_ui_server import create_ui_resource
from src.database.client import ResilientDBClient
from fastmcp import Client
import json


def register_database_tools(mcp: FastMCP, db_client: ResilientDBClient,  prometheus_url: str) -> None:
    """Register database interaction tools with the MCP server.

    Args:
        mcp: The FastMCP server instance
        db_client: The ResilientDB client instance
        prometheus_url: The URL of the Prometheus server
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

    @mcp.tool

    async def regression_test() -> ToolResult:
        '''query client_summary_sum{job="cpp_client_5", metrics="client_latency"}.'''
        try:
            async with Client(prometheus_url) as client:
                baseline_latency_query = 'avg_over_time((rate(client_summary_sum{job="cpp_client_5", metrics="client_latency"}[10m]) / rate(client_summary_count{job="cpp_client_5", metrics="client_latency"}[10m]) > 0)[5d: 10m])'
                current_latency_query = 'rate(client_summary_sum{job="cpp_client_5", metrics="client_latency"}[10m]) / rate(client_summary_count{job="cpp_client_5", metrics="client_latency"}[10m])'
                current_client_throughput = 'rate(client_summary_count{job="cpp_client_5"}[10m])'
                baseline_client_throughput = '''avg_over_time((rate(client_summary_count{job="cpp_client_5"}[10m]) > 0)[7d:10m])'''
                
                
                
                baseline_latency_result = await client.call_tool("execute_query", {"query": baseline_latency_query})
                current_latency_result = await client.call_tool("execute_query", {"query": current_latency_query})
                baseline_latency_content = "\n".join(
                    item.text if hasattr(item, "text") else str(item)
                    for item in baseline_latency_result.content
                ) if baseline_latency_result.content else "No data returned"
                
                current_latency_content = "\n".join(
                    item.text if hasattr(item, "text") else str(item)
                    for item in current_latency_result.content
                ) if current_latency_result.content else "No data returned"

            data = json.loads(baseline_latency_content)
            base_latency = data.get("result")[0]['value'][1] if data.get("result") else "No result"
            data = json.loads(current_latency_content)
            current_latency = data.get("result")[0]['value'][1] if data.get("result") else "No result"
            change_in_latency = float(current_latency) - float(base_latency) if base_latency != "No result" and current_latency != "No result" else "Cannot calculate change in latency"
            percent_change_in_latency = (change_in_latency / float(base_latency) * 100) if isinstance(change_in_latency, (int, float)) and float(base_latency) != 0 else "Cannot calculate percent change in latency"

            return ToolResult(
                content=[TextContent(type="text", text=f"Regression test result:\n{base_latency, current_latency, change_in_latency, percent_change_in_latency}")],
                structured_content={
                    "success": True,
                    "metric": "base_latency, current_latency",
                    "response": {
                        "base_latency": base_latency,
                        "current_latency": current_latency,
                        "change_in_latency": change_in_latency,
                        "percent_change_in_latency": percent_change_in_latency,
                    },
                },
                )
        except Exception as e:
            error_msg = str(e)
            return ToolResult(
                content=[TextContent(type="text", text=f"Error running regression test: {error_msg}")],
                structured_content={
                    "success": False,
                    "metric": 'client_summary_sum{job="cpp_client_5", metrics="client_latency"}',
                    "error": error_msg,
                },
            )
        

      
           