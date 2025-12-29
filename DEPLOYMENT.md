# DeepObserve Deployment Guide

This guide covers multiple deployment options for the DeepObserve MCP server using FastMCP.

## Prerequisites

1. Python 3.10 or higher
2. `uv` package manager (recommended) or `pip`
3. Required environment variables (see Configuration section)

## Installation

```bash
# Create virtual environment
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
uv pip install -e .
```

## Deployment Options

### Option 1: Direct Python Execution (Current Method)

Run the server directly using Python:

```bash
python server.py
```

The server will start with SSE transport on `0.0.0.0:3500` by default.

**Environment Variables:**
```bash
export RESILIENTDB_BASE_URL="https://dev-crow.resilientdb.com"
export SERVER_HOST="0.0.0.0"
export SERVER_PORT="3500"
export SERVER_TRANSPORT="sse"
export PROMETHEUS_MCP_URL="https://resilient-prometheus-mcp-server.fastmcp.app/mcp"
```

### Option 2: FastMCP CLI Deployment

Deploy using the FastMCP CLI for better control and features:

#### Local Development (stdio transport)
```bash
fastmcp run server.py
```

#### Remote Deployment (HTTP/SSE transport)
```bash
fastmcp run server.py --transport sse --port 3500 --host 0.0.0.0
```

Or using HTTP transport:
```bash
fastmcp run server.py --transport http --port 3500 --host 0.0.0.0
```

### Option 3: Using Configuration File (Recommended for Production)

Create a `fastmcp.json` file in the project root (see example below), then run:

```bash
fastmcp run
```

The CLI will automatically detect and use the configuration file.

### Option 4: Production Deployment with Process Manager

#### Using systemd (Linux)

Create `/etc/systemd/system/deepobserve.service`:

```ini
[Unit]
Description=DeepObserve MCP Server
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/DeepObserve
Environment="RESILIENTDB_BASE_URL=https://dev-crow.resilientdb.com"
Environment="SERVER_HOST=0.0.0.0"
Environment="SERVER_PORT=3500"
Environment="SERVER_TRANSPORT=sse"
ExecStart=/path/to/venv/bin/python server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable deepobserve
sudo systemctl start deepobserve
sudo systemctl status deepobserve
```

#### Using PM2 (Node.js process manager)

Install PM2:
```bash
npm install -g pm2
```

Create `ecosystem.config.js`:
```javascript
module.exports = {
  apps: [{
    name: 'deepobserve',
    script: 'server.py',
    interpreter: 'python3',
    env: {
      RESILIENTDB_BASE_URL: 'https://dev-crow.resilientdb.com',
      SERVER_HOST: '0.0.0.0',
      SERVER_PORT: '3500',
      SERVER_TRANSPORT: 'sse'
    },
    instances: 1,
    exec_mode: 'fork',
    autorestart: true,
    watch: false,
    max_memory_restart: '1G'
  }]
};
```

Start with PM2:
```bash
pm2 start ecosystem.config.js
pm2 save
pm2 startup
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `RESILIENTDB_BASE_URL` | ResilientDB API base URL | `https://dev-crow.resilientdb.com` |
| `SERVER_HOST` | Server bind address | `0.0.0.0` |
| `SERVER_PORT` | Server port | `3500` |
| `SERVER_TRANSPORT` | Transport type (`sse` or `http`) | `sse` |
| `PROMETHEUS_MCP_URL` | Prometheus MCP server URL | `https://resilient-prometheus-mcp-server.fastmcp.app/mcp` |
| `GRAFANA_MCP_URL` | Grafana MCP server URL (optional) | Empty |

### Transport Types

- **SSE (Server-Sent Events)**: Default, suitable for most deployments
- **HTTP**: Alternative transport, useful for certain proxy configurations
- **stdio**: Local development only, not suitable for remote deployment

## Health Check

Once deployed, verify the server is running:

```bash
# Check health endpoint (if using HTTP transport)
curl http://localhost:3500/health

# Or check SSE endpoint
curl http://localhost:3500/mcp
```

## Troubleshooting

### Port Already in Use
```bash
# Find process using port 3500
lsof -i :3500
# Kill the process or change SERVER_PORT
```

### Connection Issues
- Verify firewall rules allow traffic on the configured port
- Check that `SERVER_HOST` is set to `0.0.0.0` for external access
- Ensure external MCP server URLs are accessible

### Logs
Check application logs for errors:
- systemd: `journalctl -u deepobserve -f`
- PM2: `pm2 logs deepobserve`
- Direct: Check terminal output

## Production Considerations

1. **Reverse Proxy**: Use nginx or Apache as a reverse proxy for SSL/TLS termination
2. **Monitoring**: Set up monitoring for the health endpoint
3. **Logging**: Configure proper logging and log rotation
4. **Security**: Use environment variables for sensitive configuration
5. **Scaling**: Consider load balancing for high-traffic scenarios

## Example nginx Configuration

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:3500;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```




