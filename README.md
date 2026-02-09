# Avossistant
A local AI assistant built on top of Ollama, enabled via MCP

## Local Setup:
**Clone the repository**
- `git clone <repo-url>`

1. Install `uv`
- Use your package manager of choice or directly install

2. Set up your virtual environment (venv)
- run `uv venv` in the root directory

3. Sync dependencies
- run `uv sync` to download and sync the dependencies

4. Install Ollama on your computer (in command line using your package manager)

5. Pull the model we are using (5.2 gb)
- run `ollama pull qwen3` -> Will take up to 1hr

6. Run the CLI
- cd into src 
- run `uv run main.py server.py` to initialize the CLI
- type ping to test the tool, or `quit` to end the chat
- run `uv run main.py server.py --gui` to use the assistant with a GUI
- click disconnect, then `ctrl + c in` the terminal to stop the gui