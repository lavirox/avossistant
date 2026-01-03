from mcp.server.fastmcp import FastMCP

mcp = FastMCP("stub-server")

@mcp.tool()
def ping() -> str:
    """Health check tool"""
    return "pong"

if __name__ == "__main__":
    mcp.run()