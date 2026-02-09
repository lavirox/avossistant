import asyncio
import sys
import signal
import subprocess
import os
from client import MCPClient


def start_gui(server_path: str):
    """Launch the Streamlit GUI with server path"""
    # Set environment variable so gui.py can access the server path
    os.environ['MCP_SERVER_PATH'] = server_path
    
    # Use shell=False and pass command as list for better control
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "gui.py"],
        stdout=sys.stdout,
        stderr=sys.stderr
    )
    
    def cleanup(sig=None, frame=None):
        """Clean shutdown of subprocess"""
        print("\n[MAIN] Shutting down...")
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            print("[MAIN] Force killing...")
            proc.kill()
        sys.exit(0)
    
    # Register signal handlers
    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)
    
    try:
        proc.wait()
    except KeyboardInterrupt:
        cleanup()


async def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <path_to_server_script> [--gui]")
        print("   or: MCP_SERVER_PATH=./server.py uv run streamlit run gui.py")
        sys.exit(1)
    
    server_path = sys.argv[1]
    
    # Check for GUI flag
    if len(sys.argv) >= 3 and sys.argv[2] == "--gui":
        start_gui(server_path)
        return

    # Normal CLI mode
    client = MCPClient()
    try:
        await client.connect_to_server(server_path)
        await client.chat_loop()
    finally:
        await client.cleanup()


if __name__ == "__main__":
    asyncio.run(main())