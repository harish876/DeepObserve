# DeepObserve
MCP Server for Deep Observability into ResilientDB

## Overview

DeepObserve is a Model Context Protocol (MCP) server that provides observability tools for ResilientDB, a blockchain database. It acts as an **MCP Hub** that combines:

- **Database Operations**: Commit key-value pairs, query data, and interact with ResilientDB
- **Prometheus Integration**: Proxied from external Prometheus MCP server
- **Grafana Integration**: Proxied from external Grafana MCP server (optional)
- **UI Tools**: Send websites as UI elements (coming soon)

The server uses FastMCP's built-in proxy functionality to mount external MCP servers, creating a unified hub where all tools are accessible through a single endpoint.

## Project Structure

```
DeepObserve/
├── server.py              # Main MCP server entry point
├── pyproject.toml         # Project dependencies and metadata
├── src/
│   ├── config.py          # Configuration settings
│   ├── database/
│   │   ├── client.py      # ResilientDB API client
│   │   └── tools.py        # Database MCP tools
│   └── resources/
│       └── healthcheck.py  # Healthcheck resource
```

## Setup

1. Create and activate virtual environment:
```bash
uv venv
source .venv/bin/activate
```

2. Install dependencies:
```bash
uv pip install -e .
```

## Running the Server

Run the server directly with Python:
```bash
python server.py
```

The server will start with SSE transport on `0.0.0.0:3500` by default.

## Configuration

Environment variables:
- `RESILIENTDB_BASE_URL`: Base URL for ResilientDB API (default: `https://dev-crow.resilientdb.com`)
- `SERVER_HOST`: Server host (default: `0.0.0.0`)
- `SERVER_PORT`: Server port (default: `3500`)
- `SERVER_TRANSPORT`: Transport type (default: `sse`)
- `PROMETHEUS_MCP_URL`: URL of Prometheus MCP server (default: `https://resilient-prometheus-mcp-server.fastmcp.app/mcp`)
- `GRAFANA_MCP_URL`: URL of Grafana MCP server (optional, empty by default)

## Resources

### Healthcheck

The server exposes a healthcheck resource at `healthcheck://status` that returns:
- `status`: Server health status
- `service`: Service name
- `timestamp`: Current timestamp
- `version`: Server version

If running with HTTP transport, a `/health` endpoint is also available for monitoring systems.

## Database Tools

### commit_key_value

Commits a key-value pair transaction to ResilientDB.

**Parameters:**
- `key` (str): The key (id) for the transaction
- `value` (str): The value to store in the database

**Returns:**
- Structured response with success status, key, value, and API response

**Example:**
```python
commit_key_value(key="user_4", value="user_1")
```

### get_key_value

Retrieves a value from ResilientDB by its key.

**Parameters:**
- `key` (str): The key (id) to retrieve from the database

**Returns:**
- Structured response with success status, key, value, and API response

**Example:**
```python
get_key_value(key="user_4")
```

## External MCP Server Integration

The server acts as an MCP hub, proxying external MCP servers using FastMCP's built-in proxy functionality. External servers are automatically mounted with prefixes:

- **Prometheus tools**: Prefixed with `prometheus_` (e.g., `prometheus_query`, `prometheus_range_query`)
- **Grafana tools**: Prefixed with `grafana_` (e.g., `grafana_dashboard`, `grafana_panel`)

All tools, resources, and prompts from external servers are automatically available through the main server. The proxy handles:
- Session isolation for concurrent requests
- Transport bridging (e.g., remote SSE to local stdio)
- Advanced MCP features (sampling, elicitation, logging, progress)

To add more external MCP servers, update the `mount_external_servers()` function in `src/mcp_hub/proxy.py`.
