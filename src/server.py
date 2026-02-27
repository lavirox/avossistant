from mcp.server.fastmcp import FastMCP

mcp = FastMCP("stub-server")

DB_PATH = "data/tasks.db"


@mcp.tool()
def ping() -> str:
    """Health check tool for testing to make sure tools can be executed"""
    return "pong"


if __name__ == "__main__":
    mcp.run()