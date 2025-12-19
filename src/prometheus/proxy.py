"""Proxy tools from external Prometheus MCP server."""

import asyncio
from fastmcp import FastMCP, Client
from fastmcp.tools.tool import ToolResult
from mcp.types import TextContent


def create_proxy_tool(mcp: FastMCP, prometheus_url: str, tool_name: str, tool_description: str):
    """Create a proxy tool for a Prometheus MCP server tool.

    Args:
        mcp: The FastMCP server instance
        prometheus_url: URL of the external Prometheus MCP server
        tool_name: Name of the tool to proxy
        tool_description: Description of the tool
    """
    # Create a proxy function that will be registered as a tool
    async def proxy_tool(**kwargs) -> ToolResult:
        """Proxy tool for Prometheus MCP server.

        Args:
            **kwargs: Arguments to pass to the Prometheus tool

        Returns:
            ToolResult with the response from Prometheus server
        """
        try:
            async with Client(prometheus_url) as client:
                result = await client.call_tool(tool_name, kwargs)

                # Format the response
                if result.content:
                    text_content = "\n".join(
                        item.text if hasattr(item, "text") else str(item)
                        for item in result.content
                    )
                else:
                    text_content = "No content returned"

                return ToolResult(
                    content=[TextContent(type="text", text=text_content)],
                    structured_content={
                        "success": not result.isError if hasattr(result, "isError") else True,
                        "tool": tool_name,
                        "result": result.content if hasattr(result, "content") else result,
                        "error": result.error if hasattr(result, "error") else None,
                    },
                )
        except Exception as e:
            error_msg = str(e)
            return ToolResult(
                content=[TextContent(type="text", text=f"Error calling Prometheus tool: {error_msg}")],
                structured_content={
                    "success": False,
                    "tool": tool_name,
                    "error": error_msg,
                },
            )

    # Update function metadata
    proxy_tool.__name__ = f"prometheus_{tool_name}"
    proxy_tool.__doc__ = tool_description or f"Proxy tool for Prometheus: {tool_name}"

    # Register the tool
    mcp.tool(name=f"prometheus_{tool_name}")(proxy_tool)


async def fetch_prometheus_tools(prometheus_url: str):
    """Fetch available tools from the Prometheus MCP server.

    Args:
        prometheus_url: URL of the external Prometheus MCP server

    Returns:
        List of tool information dictionaries
    """
    try:
        async with Client(prometheus_url) as client:
            tools = await client.list_tools()
            # list_tools() returns a list directly, not an object with .tools attribute
            if isinstance(tools, list):
                return [
                    {
                        "name": tool.name,
                        "description": tool.description or f"Prometheus tool: {tool.name}",
                    }
                    for tool in tools
                ]
            else:
                # Handle case where it might be an object with .tools attribute
                tools_list = getattr(tools, "tools", tools)
                return [
                    {
                        "name": tool.name,
                        "description": tool.description or f"Prometheus tool: {tool.name}",
                    }
                    for tool in tools_list
                ]
    except Exception as e:
        print(f"Warning: Could not connect to Prometheus MCP server at {prometheus_url}: {e}")
        import traceback
        traceback.print_exc()
        return []


def register_prometheus_tools_sync(mcp: FastMCP, prometheus_url: str) -> None:
    """Register Prometheus tools synchronously by proxying from external MCP server.

    Args:
        mcp: The FastMCP server instance
        prometheus_url: URL of the external Prometheus MCP server
    """
    try:
        # Fetch tools from Prometheus server
        tools = asyncio.run(fetch_prometheus_tools(prometheus_url))

        if not tools:
            print("Warning: No Prometheus tools found. Prometheus tools will not be available.")
            return

        # Create proxy tools for each Prometheus tool
        for tool_info in tools:
            create_proxy_tool(
                mcp,
                prometheus_url,
                tool_info["name"],
                tool_info["description"],
            )

        print(f"Successfully registered {len(tools)} Prometheus tools")
    except Exception as e:
        print(f"Warning: Could not register Prometheus tools: {e}")
        print("Prometheus tools will not be available.")

