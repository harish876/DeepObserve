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
        """Run a regression test comparing current vs baseline client latency and throughput."""
        
        # baseline_latency_query = 'avg_over_time((rate(client_summary_sum{job="cpp_client_5", metrics="client_latency"}[10m]) / rate(client_summary_count{job="cpp_client_5", metrics="client_latency"}[10m]) > 0)[7d: 10m])'
        # current_latency_query = 'rate(client_summary_sum{job="cpp_client_5", metrics="client_latency"}[3h]) / rate(client_summary_count{job="cpp_client_5", metrics="client_latency"}[10m])'
        # current_client_throughput = 'rate(client_summary_count{job="cpp_client_5"}[3h])'
        # baseline_client_throughput = '''avg_over_time((rate(client_summary_count{job="cpp_client_5"}[10m]) > 0)[7d:10m])'''
        
        CURRENT_WINDOW = "1h"
        BASELINE_WINDOW = "7d"
        SUBQUERY_STEP = "10m"

        baseline_latency_query = f'''
        avg_over_time((
            rate(client_summary_sum{{job="cpp_client_5", metrics="client_latency"}}[{CURRENT_WINDOW}])
            /
            rate(client_summary_count{{job="cpp_client_5", metrics="client_latency"}}[{CURRENT_WINDOW}])
            > 0
        )[{BASELINE_WINDOW}:{SUBQUERY_STEP}])
        '''

        current_latency_query = f'''
        rate(client_summary_sum{{job="cpp_client_5", metrics="client_latency"}}[{CURRENT_WINDOW}])
        /
        rate(client_summary_count{{job="cpp_client_5", metrics="client_latency"}}[{CURRENT_WINDOW}])
        '''

        current_client_throughput = f'''
        rate(client_summary_count{{job="cpp_client_5"}}[{CURRENT_WINDOW}])
        '''

        baseline_client_throughput = f'''
        avg_over_time((
            rate(client_summary_count{{job="cpp_client_5"}}[{CURRENT_WINDOW}]) > 0
        )[{BASELINE_WINDOW}:{SUBQUERY_STEP}])
        '''
        
        
        def extract_value(result) -> float | None:
            """Extract the scalar value from a Prometheus query result."""
            
            content = "\n".join(
                item.text if hasattr(item, "text") else str(item)
                for item in result.content
            ) if result.content else None
            if not content:
                return None

            data = json.loads(content)
            results = data.get("result", [])
            return float(results[0]["value"][1]) if results else None
        
        
        def compute_change(current: float | None, baseline: float | None) -> tuple[float | None, float | None]:
            """Compute absolute and percent change between current and baseline."""
            
            if current is None or baseline is None or baseline == 0:
                return None, None
            change = current - baseline
            percent = (change / baseline) * 100
            return change, percent
        
        def build_summary(
        baseline_latency, current_latency, latency_pct,
        baseline_throughput, current_throughput, throughput_pct) -> str:
            """Build a human-readable summary interpreting the regression test results."""
            lines = ["Regression Test Results:\n"]

            # Latency analysis
            if latency_pct is not None:
                direction = "increased" if latency_pct > 0 else "decreased"
                lines.append(f"Latency {direction} by {abs(latency_pct):.2f}% "
                            f"(Baseline: {baseline_latency:.4f}s → Current: {current_latency:.4f}s).")
            else:
                lines.append("Latency: insufficient data to compare.")

            # Throughput analysis
            if throughput_pct is not None:
                direction = "decreased" if throughput_pct < 0 else "increased"
                lines.append(f"Throughput {direction} by {abs(throughput_pct):.2f}% "
                            f"(Baseline: {baseline_throughput:.4f} req/s → Current: {current_throughput:.4f} req/s).")
            else:
                lines.append("Throughput: insufficient data to compare.")

            # Interpretation
            if latency_pct is not None and throughput_pct is not None:
                if latency_pct > 0 and throughput_pct < 0:
                    lines.append(
                        "\nInterpretation: Latency has increased while throughput has dropped. "
                        "This suggests the system is processing requests more slowly than during the baseline period, "
                        "likely due to increased load, resource contention, or a performance regression in the consensus layer."
                    )
                elif latency_pct > 0 and throughput_pct >= 0:
                    lines.append(
                        "\nInterpretation: Latency has increased but throughput remains stable or has improved. "
                        "This could indicate that individual requests are taking longer to process, "
                        "possibly due to larger transaction sizes or increased processing overhead."
                    )
                elif latency_pct <= 0 and throughput_pct < 0:
                    lines.append(
                        "\nInterpretation: Latency has improved but throughput has dropped. "
                        "The system is handling fewer requests but processing them faster. "
                        "This may indicate reduced client load rather than a system issue."
                    )
                elif latency_pct <= 0 and throughput_pct >= 0:
                    lines.append(
                        "\nInterpretation: Both latency and throughput have improved compared to the baseline. "
                        "The system appears to be performing better than the last active period."
                    )

            return "\n".join(lines)
        
        
        try:
            async with Client(prometheus_url) as client:
                baseline_latency_result = await client.call_tool("execute_query", {"query": baseline_latency_query})
                current_latency_result = await client.call_tool("execute_query", {"query": current_latency_query})
                baseline_throughput_result = await client.call_tool("execute_query", {"query": baseline_client_throughput})
                current_throughput_result = await client.call_tool("execute_query", {"query": current_client_throughput})
                
            base_latency = extract_value(baseline_latency_result)
            current_latency = extract_value(current_latency_result)
            base_throughput = extract_value(baseline_throughput_result)
            current_throughput = extract_value(current_throughput_result)
            change_in_latency, percent_change_in_latency = compute_change(current_latency, base_latency)
            change_in_throughput, percent_change_in_throughput = compute_change(current_throughput, base_throughput)

            summary = (
              build_summary(
                base_latency, current_latency, percent_change_in_latency,
                base_throughput, current_throughput, percent_change_in_throughput )
            )

            return ToolResult(
                content=[TextContent(type="text", text=f"{summary}")],
                structured_content={
                    "success": True,
                    "latency": {
                        "baseline": base_latency,
                        "current": current_latency,
                        "change": change_in_latency,
                        "percent_change": percent_change_in_latency,
                    },
                    "throughput": {
                        "baseline": base_throughput,
                        "current": current_throughput,
                        "change": change_in_throughput,
                        "percent_change": percent_change_in_throughput,
                    },
                    'Summary': summary,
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
        

      
           