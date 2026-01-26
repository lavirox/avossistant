from mcp.server.fastmcp import FastMCP
import task_store
import gmail_store

mcp = FastMCP("stub-server")

DB_PATH = "data/tasks.db"


@mcp.tool()
def ping() -> str:
    """Health check tool for testing to make sure tools can be executed"""
    return "pong"


# ============ TASK MANAGEMENT ============

@mcp.tool()
def create_task(title: str, description: str = None, due_date: str = None) -> dict:
    """Create a new task. Use this when the user wants to add a todo item or task.
    
    Args:
        title: The task title (required)
        description: Optional longer description
        due_date: Optional due date as ISO string (e.g. "2025-01-20")
    """
    return task_store.create_task(title, description, due_date)


@mcp.tool()
def list_tasks(status: str = None) -> list:
    """List all tasks. Use this when the user wants to see their tasks or todos.
    
    Args:
        status: Optional filter - "pending" or "completed". If not provided, returns all tasks.
    """
    return task_store.list_tasks(status)


@mcp.tool()
def complete_task(task_id: int) -> dict:
    """Mark a task as completed. Use this when the user finishes or completes a task.
    
    Args:
        task_id: The ID of the task to complete
    """
    return task_store.complete_task(task_id)


@mcp.tool()
def delete_task(task_id: int) -> dict:
    """Delete a task. Use this when the user wants to remove a task entirely.
    
    Args:
        task_id: The ID of the task to delete
    """
    return task_store.delete_task(task_id)

# THE GMAIL TOOLS

@mcp.tool()
def list_emails(max_results: int = 10) -> list:
    """List recent emails from inbox. Use this when the user wants to check their email or see recent messages.
    
    Args:
        max_results: Number of emails to return (default 10)
    """
    return gmail_store.list_emails(max_results)


@mcp.tool()
def read_email(email_id: str) -> dict:
    """Read the full content of a specific email. Use this when the user wants to read a particular email.
    
    Args:
        email_id: The ID of the email to read (get this from list_emails)
    """
    return gmail_store.read_email(email_id)


@mcp.tool()
def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email. Use this when the user explicitly wants to send an email.
    IMPORTANT: Always confirm with the user before sending.
    
    Args:
        to: Recipient email address
        subject: Email subject line
        body: Email body text
    """
    return gmail_store.send_email(to, subject, body)


# ============ GMAIL TOOLS ============

@mcp.tool()
def list_emails(max_results: int = 10) -> list:
    """List recent emails from inbox. Use this when the user wants to check their email or see recent messages.
    
    Args:
        max_results: Number of emails to return (default 10)
    """
    return gmail_store.list_emails(max_results)


@mcp.tool()
def read_email(email_id: str) -> dict:
    """Read the full content of a specific email. Use this when the user wants to read a particular email.
    
    Args:
        email_id: The ID of the email to read (get this from list_emails)
    """
    return gmail_store.read_email(email_id)


@mcp.tool()
def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email. Use this when the user explicitly wants to send an email.
    IMPORTANT: Always confirm with the user before sending.
    
    Args:
        to: Recipient email address
        subject: Email subject line
        body: Email body text
    """
    return gmail_store.send_email(to, subject, body)


if __name__ == "__main__":
    mcp.run()