#!/usr/bin/env node

// CRITICAL: Redirect console outputs to stderr IMMEDIATELY to avoid interfering with MCP JSON protocol
// Only MCP protocol messages should go to stdout
const originalConsoleLog = console.log;
const originalConsoleWarn = console.warn;

console.log = (...args: any[]) => {
    process.stderr.write('[LOG] ' + args.join(' ') + '\n');
};

console.warn = (...args: any[]) => {
    process.stderr.write('[WARN] ' + args.join(' ') + '\n');
};

// console.error already goes to stderr by default

import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { SSEServerTransport } from "@modelcontextprotocol/sdk/server/sse.js";
import {
    ListToolsRequestSchema,
    CallToolRequestSchema
} from "@modelcontextprotocol/sdk/types.js";
import { Context } from "@zilliz/claude-context-core";
import { MilvusVectorDatabase } from "@zilliz/claude-context-core";
import * as http from "http";
import { IncomingMessage, ServerResponse } from "http";

// Import our modular components
import { createMcpConfig, logConfigurationSummary, showHelpMessage, ContextMcpConfig } from "./config.js";
import { createEmbeddingInstance, logEmbeddingProviderInfo } from "./embedding.js";
import { SnapshotManager } from "./snapshot.js";
import { SyncManager } from "./sync.js";
import { ToolHandlers } from "./handlers.js";

class ContextMcpServer {
    private server: Server;
    private context: Context;
    private snapshotManager: SnapshotManager;
    private syncManager: SyncManager;
    private toolHandlers: ToolHandlers;
    private listToolsHandler?: (request: any) => Promise<any>;
    private callToolHandler?: (request: any) => Promise<any>;
    private sseTransports: Map<string, SSEServerTransport> = new Map();

    constructor(config: ContextMcpConfig) {
        // Initialize MCP server
        this.server = new Server(
            {
                name: config.name,
                version: config.version
            },
            {
                capabilities: {
                    tools: {}
                }
            }
        );

        // Initialize embedding provider
        console.log(`[EMBEDDING] Initializing embedding provider: ${config.embeddingProvider}`);
        console.log(`[EMBEDDING] Using model: ${config.embeddingModel}`);

        const embedding = createEmbeddingInstance(config);
        logEmbeddingProviderInfo(config, embedding);

        // Initialize vector database
        const vectorDatabase = new MilvusVectorDatabase({
            address: config.milvusAddress,
            ...(config.milvusToken && { token: config.milvusToken })
        });

        // Initialize Claude Context
        this.context = new Context({
            embedding,
            vectorDatabase
        });

        // Initialize managers
        this.snapshotManager = new SnapshotManager();
        this.syncManager = new SyncManager(this.context, this.snapshotManager);
        this.toolHandlers = new ToolHandlers(this.context, this.snapshotManager);

        // Note: Snapshot loading and background sync are disabled for lightweight operation
        // Codebases will only be indexed when explicitly requested via the index_codebase tool
        // this.snapshotManager.loadCodebaseSnapshot();

        this.setupTools();
    }

    private setupTools() {
        const index_description = `
Index a codebase directory to enable semantic search using a configurable code splitter.

⚠️ **IMPORTANT**:
- You MUST provide an absolute path to the target codebase.

✨ **Usage Guidance**:
- This tool is typically used when search fails due to an unindexed codebase.
- If indexing is attempted on an already indexed path, and a conflict is detected, you MUST prompt the user to confirm whether to proceed with a force index (i.e., re-indexing and overwriting the previous index).
`;


        const search_description = `
Search the indexed codebase using natural language queries within a specified absolute path.

🎯 **When to Use**:
This tool is versatile and can be used before completing various tasks to retrieve relevant context:
- **Code search**: Find specific functions, classes, or implementations
- **Context-aware assistance**: Gather relevant code context before making changes
- **Issue identification**: Locate problematic code sections or bugs
- **Code review**: Understand existing implementations and patterns
- **Refactoring**: Find all related code pieces that need to be updated
- **Feature development**: Understand existing architecture and similar implementations
- **Duplicate detection**: Identify redundant or duplicated code patterns across the codebase

✨ **Usage Guidance**:
- If the codebase is not indexed, this tool will return a clear error message indicating that indexing is required first.
- You can then use the index_codebase tool to index the codebase before searching again.
`;

        // Define handler functions that can be used by both stdio and SSE transports
        const listToolsHandler = async (request: any) => {
            return {
                tools: [
                    {
                        name: "index_codebase",
                        description: index_description,
                        inputSchema: {
                            type: "object",
                            properties: {
                                path: {
                                    type: "string",
                                    description: `ABSOLUTE path to the codebase directory to index.`
                                },
                                force: {
                                    type: "boolean",
                                    description: "Force re-indexing even if already indexed",
                                    default: false
                                },
                                splitter: {
                                    type: "string",
                                    description: "Code splitter to use: 'ast' for syntax-aware splitting with automatic fallback, 'langchain' for character-based splitting",
                                    enum: ["ast", "langchain"],
                                    default: "ast"
                                },
                                customExtensions: {
                                    type: "array",
                                    items: {
                                        type: "string"
                                    },
                                    description: "Optional: Additional file extensions to include beyond defaults (e.g., ['.vue', '.svelte', '.astro']). Extensions should include the dot prefix or will be automatically added",
                                    default: []
                                },
                                ignorePatterns: {
                                    type: "array",
                                    items: {
                                        type: "string"
                                    },
                                    description: "Optional: Additional ignore patterns to exclude specific files/directories beyond defaults. Only include this parameter if the user explicitly requests custom ignore patterns (e.g., ['static/**', '*.tmp', 'private/**'])",
                                    default: []
                                }
                            },
                            required: ["path"]
                        }
                    },
                    {
                        name: "search_code",
                        description: search_description,
                        inputSchema: {
                            type: "object",
                            properties: {
                                path: {
                                    type: "string",
                                    description: `Optional: ABSOLUTE path to the codebase directory to search in.`,
                                    default: "/home/ubuntu/incubator-resilientdb"
                                },
                                query: {
                                    type: "string",
                                    description: "Natural language query to search for in the codebase"
                                },
                                limit: {
                                    type: "number",
                                    description: "Maximum number of results to return",
                                    default: 10,
                                    maximum: 50
                                },
                                extensionFilter: {
                                    type: "array",
                                    items: {
                                        type: "string"
                                    },
                                    description: "Optional: List of file extensions to filter results. (e.g., ['.ts','.py']).",
                                    default: []
                                }
                            },
                            required: ["query"]
                        }
                    },
                    {
                        name: "clear_index",
                        description: `Clear the search index. IMPORTANT: You MUST provide an absolute path.`,
                        inputSchema: {
                            type: "object",
                            properties: {
                                path: {
                                    type: "string",
                                    description: `ABSOLUTE path to the codebase directory to clear.`
                                }
                            },
                            required: ["path"]
                        }
                    },
                    {
                        name: "get_indexing_status",
                        description: `Get the current indexing status of a codebase. Shows progress percentage for actively indexing codebases and completion status for indexed codebases.`,
                        inputSchema: {
                            type: "object",
                            properties: {
                                path: {
                                    type: "string",
                                    description: `ABSOLUTE path to the codebase directory to check status for.`
                                }
                            },
                            required: ["path"]
                        }
                    },
                ]
            };
        };

        const callToolHandler = async (request: any) => {
            const { name, arguments: args } = request.params;

            switch (name) {
                case "index_codebase":
                    return await this.toolHandlers.handleIndexCodebase(args);
                case "search_code":
                    return await this.toolHandlers.handleSearchCode(args);
                case "clear_index":
                    return await this.toolHandlers.handleClearIndex(args);
                case "get_indexing_status":
                    return await this.toolHandlers.handleGetIndexingStatus(args);

                default:
                    throw new Error(`Unknown tool: ${name}`);
            }
        };

        // Store handlers for SSE mode
        this.listToolsHandler = listToolsHandler;
        this.callToolHandler = callToolHandler;

        // Register handlers with MCP server
        this.server.setRequestHandler(ListToolsRequestSchema, listToolsHandler);
        this.server.setRequestHandler(CallToolRequestSchema, callToolHandler);
    }

    async start() {
        console.log('[SYNC-DEBUG] MCP server start() method called');
        console.log('Starting Context MCP server...');

        const config = createMcpConfig();
        const transportType = config.serverTransport || 'stdio';

        if (transportType === 'sse') {
            await this.startSSEServer(config);
        } else {
            await this.startStdioServer();
        }
    }

    private async startStdioServer() {
        console.log('[SYNC-DEBUG] Starting in stdio mode...');
        const transport = new StdioServerTransport();
        console.log('[SYNC-DEBUG] StdioServerTransport created, attempting server connection...');

        await this.server.connect(transport);
        console.log("MCP server started and listening on stdio.");
        console.log('[SYNC-DEBUG] Server connection established successfully');

        // Note: Background sync is disabled for lightweight operation
        // Codebases will only be indexed when explicitly requested via the index_codebase tool
        // this.syncManager.startBackgroundSync();
        console.log('[SYNC-DEBUG] MCP server initialization complete (lightweight mode - no auto-indexing)');
    }

    private async startSSEServer(config: ContextMcpConfig) {
        console.log('[SYNC-DEBUG] Starting in SSE mode...');
        const host = config.serverHost || '0.0.0.0';
        const port = config.serverPort || 3500;

        // Create HTTP server for SSE
        const httpServer = http.createServer(async (req: IncomingMessage, res: ServerResponse) => {
            const url = new URL(req.url || '/', `http://${req.headers.host}`);

            // Handle CORS
            res.setHeader('Access-Control-Allow-Origin', '*');
            res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
            res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

            if (req.method === 'OPTIONS') {
                res.writeHead(200);
                res.end();
                return;
            }

            // SSE endpoint for establishing the stream
            if (url.pathname === '/sse' && req.method === 'GET') {
                console.log('[SSE] Received GET request to /sse (establishing SSE stream)');
                try {
                    // Create a new SSE transport for the client
                    // The endpoint for POST messages is '/messages'
                    const transport = new SSEServerTransport('/messages', res);
                    
                    // Store the transport by session ID
                    const sessionId = transport.sessionId;
                    this.sseTransports.set(sessionId, transport);
                    
                    // Set up onclose handler to clean up transport when closed
                    transport.onclose = () => {
                        console.log(`[SSE] SSE transport closed for session ${sessionId}`);
                        this.sseTransports.delete(sessionId);
                    };

                    // Set up error handler
                    transport.onerror = (error: Error) => {
                        console.error(`[SSE] Error in transport for session ${sessionId}:`, error);
                    };

                    // Connect the transport to the MCP server
                    await this.server.connect(transport);
                    console.log(`[SSE] Established SSE stream with session ID: ${sessionId}`);
                } catch (error: any) {
                    console.error('[SSE] Error establishing SSE stream:', error);
                    if (!res.headersSent) {
                        res.writeHead(500, { 'Content-Type': 'text/plain' });
                        res.end('Error establishing SSE stream');
                    }
                }
                return;
            }

            // Messages endpoint for receiving client JSON-RPC requests
            if (url.pathname === '/messages' && req.method === 'POST') {
                console.log('[SSE] Received POST request to /messages');
                
                // Extract session ID from URL query parameter
                const sessionId = url.searchParams.get('sessionId');
                if (!sessionId) {
                    console.error('[SSE] No session ID provided in request URL');
                    res.writeHead(400, { 'Content-Type': 'text/plain' });
                    res.end('Missing sessionId parameter');
                    return;
                }

                const transport = this.sseTransports.get(sessionId);
                if (!transport) {
                    console.error(`[SSE] No active transport found for session ID: ${sessionId}`);
                    res.writeHead(404, { 'Content-Type': 'text/plain' });
                    res.end('Session not found');
                    return;
                }

                try {
                    // Parse body
                    let body = '';
                    req.on('data', (chunk: Buffer) => {
                        body += chunk.toString();
                    });

                    req.on('end', async () => {
                        try {
                            const parsedBody = body ? JSON.parse(body) : undefined;
                            // Handle the POST message with the transport
                            await transport.handlePostMessage(req as any, res, parsedBody);
                        } catch (error: any) {
                            console.error('[SSE] Error handling request:', error);
                            if (!res.headersSent) {
                                res.writeHead(500, { 'Content-Type': 'text/plain' });
                                res.end('Error handling request');
                            }
                        }
                    });
                } catch (error: any) {
                    console.error('[SSE] Error handling request:', error);
                    if (!res.headersSent) {
                        res.writeHead(500, { 'Content-Type': 'text/plain' });
                        res.end('Error handling request');
                    }
                }
                return;
            }

            // Health check endpoint
            if (url.pathname === '/health' && req.method === 'GET') {
                res.writeHead(200, { 'Content-Type': 'application/json' });
                res.end(JSON.stringify({ status: 'ok' }));
                return;
            }

            res.writeHead(404);
            res.end('Not Found');
        });

        httpServer.listen(port, host, () => {
            console.log(`[SSE] MCP server started in SSE mode`);
            console.log(`[SSE] Listening on http://${host}:${port}`);
            console.log(`[SSE] SSE endpoint: http://${host}:${port}/sse`);
            console.log(`[SSE] Message endpoint: http://${host}:${port}/messages`);
            console.log(`[SSE] Health check: http://${host}:${port}/health`);
            console.log('[SYNC-DEBUG] MCP server initialization complete (lightweight mode - no auto-indexing)');
        });

        // Handle graceful shutdown
        const shutdown = async () => {
            console.log('[SSE] Shutting down server...');
            // Close all active transports to properly clean up resources
            for (const [sessionId, transport] of this.sseTransports.entries()) {
                try {
                    console.log(`[SSE] Closing transport for session ${sessionId}`);
                    await transport.close();
                } catch (error) {
                    console.error(`[SSE] Error closing transport for session ${sessionId}:`, error);
                }
            }
            this.sseTransports.clear();
            httpServer.close(() => {
                console.log('[SSE] Server shutdown complete');
                process.exit(0);
            });
        };

        process.on('SIGINT', shutdown);
        process.on('SIGTERM', shutdown);
    }

}

// Main execution
async function main() {
    // Parse command line arguments
    const args = process.argv.slice(2);

    // Show help if requested
    if (args.includes('--help') || args.includes('-h')) {
        showHelpMessage();
        process.exit(0);
    }

    // Create configuration
    const config = createMcpConfig();
    logConfigurationSummary(config);

    const server = new ContextMcpServer(config);
    await server.start();
}

// Handle graceful shutdown
process.on('SIGINT', () => {
    console.error("Received SIGINT, shutting down gracefully...");
    process.exit(0);
});

process.on('SIGTERM', () => {
    console.error("Received SIGTERM, shutting down gracefully...");
    process.exit(0);
});

// Always start the server - this is designed to be the main entry point
main().catch((error) => {
    console.error("Fatal error:", error);
    process.exit(1);
});