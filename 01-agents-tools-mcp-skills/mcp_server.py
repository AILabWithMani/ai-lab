"""The same tool behind an MCP server (stdio). Any MCP host can now use it, not just our agent."""
from mcp.server.mcpserver import MCPServer
import tools

mcp = MCPServer("spark")
mcp.tool()(tools.spark_stats)

if __name__ == "__main__":
    mcp.run()   # stdio
