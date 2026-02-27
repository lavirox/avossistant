import asyncio
import sys
import signal
import subprocess
import os
from client import MCPClient



async def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <path_to_server_script> [--gui]")
        print("   or: MCP_SERVER_PATH=./server.py uv run streamlit run gui.py")
        sys.exit(1)
    
    server_path = sys.argv[1]
    

    # Normal CLI mode
    client = MCPClient()
    try:
        await client.connect_to_server(server_path)
        await client.chat_loop()
    finally:
        await client.cleanup()


if __name__ == "__main__":
    asyncio.run(main())