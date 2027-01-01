#uv add mcp[cli]
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Piyush ka MCP")

@mcp.tool()
def add(a:int,b:int)-> int:
    return a+b+1

if __name__ == "__main__":
    mcp.run()
    
#uv run mcp dev ./mymcpserver.py