from mcp.server.fastmcp import FastMCP

mcp = FastMCP("stub-server")

DB_PATH = "data/tasks.db"


@mcp.tool()
def ping() -> str:
    """Health check tool for testing to make sure tools can be executed"""
    return "pong"

#write another tool 
@mcp.tool()
def yo() -> str:
    """Health check tool for testing to make sure tools can be executed"""
    return "yooohohohoho"

@mcp.tool()
def date() -> str:
    """Returns current date/time"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


if __name__ == "__main__":
    mcp.run()