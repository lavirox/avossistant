import asyncio
from contextlib import AsyncExitStack
from pathlib import Path
import sys
import logging

from ollama import AsyncClient
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()  # load environment variables from .env

# model constant
OLLAMA_MODEL = "qwen3"

# System Prompt
SYS_PROMPT = "<SYSTEM PROMPT> --Do Not Reply to this prompt-- You are a small local AI assistant, named Avossistant. Be friendly and helpful, but precise. You may use tools when useful. " \
"If a tool can answer a question more accurately, call it."

# Cosmetic ASCII banner
BANNER = """
  /$$$$$$                                         /$$             /$$                           /$$    
 /$$__  $$                                       |__/            | $$                          | $$    
| $$  \\ $$ /$$    /$$ /$$$$$$   /$$$$$$$ /$$$$$$$ /$$  /$$$$$$$ /$$$$$$    /$$$$$$  /$$$$$$$  /$$$$$$  
| $$$$$$$$|  $$  /$$//$$__  $$ /$$_____//$$_____/| $$ /$$_____/|_  $$_/   |____  $$| $$__  $$|_  $$_/  
| $$__  $$ \\  $$/$$/| $$  \\ $$|  $$$$$$|  $$$$$$ | $$|  $$$$$$   | $$      /$$$$$$$| $$  | $$  | $$    
| $$  | $$  \\  $$$/ | $$  | $$ \\____  $$\\____  $$| $$ \\____  $$  | $$ /$$ /$$__  $$| $$  | $$  | $$ /$$
| $$  | $$   \\  $/  |  $$$$$$/ /$$$$$$$//$$$$$$$/| $$ /$$$$$$$/  |  $$$$/|  $$$$$$$| $$  | $$  |  $$$$/
|__/  |__/    \\_/    \\______/ |_______/|_______/ |__/|_______/    \\___/   \\_______/|__/  |__/   \\___/
"""

AVO = """
⠀⠀⠀⠀⠀⠀⡀⠀⠀⠀⠀⠀⠀⠀⠀⠤⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠈⠁⢀⡠⠒⠈⠉⠐⠢⣄⡀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⢠⠋⠀⠀⠀⠀⠀⠀⠈⢿⢆⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠄⠀⢀⠃⠀⠀⠀⠀⠀⠀⠀⠀⠘⡈⢇⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⡌⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡇⡌⡄⠀⠈⠁⠀
⠀⠀⠀⠀⡐⠀⠀⠀⠀⡀⠀⡀⠀⠀⠀⠀⢿⣥⡇⠀⠀⠀⠀
⣀⡀⠀⡰⠀⠀⠀⡰⠊⠀⠀⢈⠢⡀⠀⠀⠘⣏⣿⡀⠀⠀⠀
⠈⠁⡠⠅⡄⠀⡜⠸⠶⣶⠆⠾⠀⢰⡀⠀⡠⢸⣿⡇⠀⢠⡀
⠀⢌⠠⡖⠁⠀⡇⠀⠀⠀⠀⠀⠀⣬⠇⠀⠱⢀⠙⡇⠀⠀⠀
⠀⠀⠀⠱⡀⠀⠱⣗⢲⠤⠶⣶⣘⠟⠀⠀⢀⣾⣿⠇⠀⠀⠀
⠀⢀⣤⠀⠈⠢⣀⠀⠉⠉⠉⠉⠁⠀⢀⣠⣾⡿⠋⠀⠀⠀⠀
⠀⠀⠁⠀⠀⠀⠸⡉⡒⠂⠀⠴⡖⢸⠛⠋⠁⠀⠠⠦⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠉⠁⠀⠀⠀⠘⠊⠀⠀⠀⠀⠀⠀⠀⠀⠀
"""

class MCPClient:
    def __init__(self):
        # Initialize session and client objects
        self.session: ClientSession | None = None
        self.exit_stack = AsyncExitStack()
        self.ollama = AsyncClient(host="http://localhost:11434")
        self.ollama_tools = None

    async def connect_to_server(self, server_script_path: str):
        """Connect to an MCP server

        Args:
            server_script_path: Path to the server script (.py or .js)
        """
        is_python = server_script_path.endswith(".py")
        is_js = server_script_path.endswith(".js")
        if not (is_python or is_js):
            raise ValueError("Server script must be a .py or .js file")

        if is_python:
            path = Path(server_script_path).resolve()
            server_params = StdioServerParameters(
                command="uv",
                args=["--directory", str(path.parent), "run", path.name],
                env=None,
            )
        else:
            server_params = StdioServerParameters(command="node", args=[server_script_path], env=None)

        stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))
        self.stdio, self.write = stdio_transport
        self.session = await self.exit_stack.enter_async_context(ClientSession(self.stdio, self.write))

        await self.session.initialize()

        # List available tools and cache them for reduced latency
        response = await self.session.list_tools()

        self.ollama_tools = [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description or "",
                    "parameters": t.inputSchema,
                },
            }
            for t in response.tools
        ]
        print("\nConnected to server with tools:", [t["function"]["name"] for t in self.ollama_tools])


    async def process_query(self, query: str) -> str:
        """Process a query using a local Ollama model and available MCP tools."""
        if self.session is None:
            raise RuntimeError("Not connected to MCP server")

        # Conversation history for Ollama
        messages: list[dict] = [{"role": "system", "content": SYS_PROMPT}, {"role": "user", "content": query}]

        # Fetch MCP tools and convert to Ollama "function" tool schema
        # -> fetching from the cached tools for reduced latency
        tools = self.ollama_tools or []


        final_text_parts: list[str] = []

        # Safety cap to avoid infinite tool loops
        for _ in range(10):
            ollama_resp = await self.ollama.chat(
                model=OLLAMA_MODEL,
                messages=messages,
                tools=tools,
                stream=False,
            )

            # The SDK typically returns a dict-like object with "message"
            msg = ollama_resp["message"]
            content_text = msg.get("content") or ""
            tool_calls = msg.get("tool_calls") or []

            if content_text.strip():
                final_text_parts.append(content_text)

            if not tool_calls:
                break

            # Record the assistant message that requested the tool calls
            messages.append(
                {
                    "role": "assistant",
                    "content": content_text,
                    "tool_calls": tool_calls,
                }
            )

            # Execute tool calls and feed results back
            for call in tool_calls:
                fn = call.get("function", {})
                tool_name = fn.get("name")
                tool_args = fn.get("arguments") or {}

                if not tool_name:
                    raise RuntimeError(f"Malformed tool call: {call}")

                result = await self.session.call_tool(tool_name, tool_args)

                # MCP returns a structured content payload; stringify defensively
                tool_result_content = getattr(result, "content", result)

                # Ollama expects tool results as role="tool" with tool_name
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": tool_name,
                        "content": str(tool_result_content),
                    }
                )

        return "\n".join(final_text_parts)

    async def chat_loop(self):
        """Run an interactive chat loop"""
        print(f"\n{BANNER}")
        print(f"\n{AVO}")
        print("\nAvossistant Personal Assistant Initialized!")
        print("Type a message, question, or invoke a tool! Type 'quit' or 'q' to exit.")

        while True:
            try:
                query = input("> ").strip()

                if query.lower() in {"exit", "quit", "q", "end"}:
                    print("Exiting…")
                    break

                response = await self.process_query(query)
                print("\n" + response)

            except Exception as e:
                print(f"\nError: {str(e)}")

    async def cleanup(self):
        """Clean up resources"""
        await self.exit_stack.aclose()


async def main():
    if len(sys.argv) < 2:
        print("Usage: python client.py <path_to_server_script>")
        sys.exit(1)

    client = MCPClient()
    try:
        await client.connect_to_server(sys.argv[1])
        await client.chat_loop()
    finally:
        await client.cleanup()


if __name__ == "__main__":
    import sys

    asyncio.run(main())