import streamlit as st
from client import MCPClient
import os
import asyncio
import traceback

st.title("🥑 Avossistant")

# Initialize session state
if 'client' not in st.session_state:
    st.session_state.client = None
    st.session_state.connected = False
    st.session_state.tools = []
    st.session_state.loop = None  # Store the event loop
if 'messages' not in st.session_state:
    st.session_state.messages = []

# Get server path from environment or use default
default_server_path = os.environ.get('MCP_SERVER_PATH', './server.py')

# Server path input
server_path = st.text_input("Server path:", value=default_server_path)

# Helper function to get or create a persistent event loop
def get_event_loop():
    """Get or create a persistent event loop for this session"""
    if st.session_state.loop is None:
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                raise RuntimeError("Loop is closed")
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        st.session_state.loop = loop
    return st.session_state.loop

def run_async(coro):
    """Run async code in the persistent event loop"""
    loop = get_event_loop()
    return loop.run_until_complete(coro)

# Connect button
if st.button("Connect") and not st.session_state.connected:
    try:
        print("[GUI DEBUG] Starting connection...")
        async def do_connect():
            client = MCPClient()
            await client.connect_to_server(server_path)
            return client
        
        client = run_async(do_connect())
        st.session_state.client = client
        st.session_state.connected = True
        st.session_state.tools = [
            t["function"]["name"] for t in client.ollama_tools
        ]
        print(f"[GUI DEBUG] Connected with tools: {st.session_state.tools}")
        st.success("✅ Connected")
        st.rerun()
    except Exception as e:
        print(f"[GUI DEBUG] Connection error: {e}")
        print(traceback.format_exc())
        st.error(f"Error: {e}")
        st.session_state.connected = False

# Show connection status
if st.session_state.connected:
    st.success("✅ Connected")
    st.write("Tools:", st.session_state.tools)

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Query input
if prompt := st.chat_input("Ask something...", disabled=not st.session_state.connected):
    print(f"[GUI DEBUG] Received prompt: {prompt}")
    
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.write(prompt)
    
    # Process query with spinner
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                print(f"[GUI DEBUG] Starting process_query for: {prompt}")
                
                async def do_query():
                    print(f"[GUI DEBUG] Inside do_query async function")
                    result = await st.session_state.client.process_query(prompt)
                    print(f"[GUI DEBUG] Got result: {result}")
                    return result
                
                response = run_async(do_query())
                print(f"[GUI DEBUG] Final response: {response}")
                st.write(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            except Exception as e:
                print(f"[GUI DEBUG] Query error: {e}")
                print(traceback.format_exc())
                error_msg = f"Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
    
    st.rerun()

# Disconnect button in sidebar
with st.sidebar:
    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.rerun()
    
    # In the Disconnect button section:
    if st.button("Disconnect") and st.session_state.connected:
        try:
            # Don't bother with cleanup - just drop the reference
            # The exit_stack will cleanup when Python GCs the object
            st.session_state.client = None
            st.session_state.connected = False
            st.session_state.tools = []
            st.session_state.messages = []
            st.session_state.loop = None  # Clear the loop so next connect gets fresh one
            st.info("Disconnected")
            st.rerun()
        except Exception as e:
            print(f"[GUI DEBUG] Disconnect error: {e}")
            st.warning(f"Error: {e}")
            # Force reset anyway
            st.session_state.client = None
            st.session_state.connected = False
            st.session_state.tools = []
            st.session_state.messages = []
            st.session_state.loop = None
