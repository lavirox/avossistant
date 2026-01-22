import sqlite3
from pathlib import Path
from datetime import datetime, timezone

# Database path - inside src/.data/
DB_PATH = Path(__file__).parent / ".data" / "tasks.db"


def _get_connection():
    """Get a database connection, creating the db/table if needed."""
    # Ensure .data folder exists
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # So we can access columns by name
    
    # Create table if it doesn't exist
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'completed')),
            created_at TEXT,
            due_date TEXT
        )
    """)
    conn.commit()
    return conn


def _row_to_dict(row):
    """Convert a sqlite Row to a regular dict."""
    return dict(row) if row else None


def create_task(title: str, description: str = None, due_date: str = None) -> dict:
    """Create a new task and return it."""
    conn = _get_connection()
    created_at = datetime.now(timezone.utc).isoformat()
    
    cursor = conn.execute(
        "INSERT INTO tasks (title, description, status, created_at, due_date) VALUES (?, ?, 'pending', ?, ?)",
        (title, description, created_at, due_date)
    )
    conn.commit()
    
    # Fetch the created task
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)).fetchone()
    conn.close()
    return _row_to_dict(row)


def list_tasks(status: str = None) -> list:
    """List all tasks, optionally filtered by status."""
    conn = _get_connection()
    
    if status:
        rows = conn.execute("SELECT * FROM tasks WHERE status = ?", (status,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM tasks").fetchall()
    
    conn.close()
    return [_row_to_dict(row) for row in rows]


def get_task(task_id: int) -> dict:
    """Get a single task by ID."""
    conn = _get_connection()
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    
    if not row:
        raise ValueError(f"Task {task_id} not found")
    return _row_to_dict(row)


def complete_task(task_id: int) -> dict:
    """Mark a task as completed."""
    conn = _get_connection()
    
    conn.execute("UPDATE tasks SET status = 'completed' WHERE id = ?", (task_id,))
    conn.commit()
    
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    
    if not row:
        raise ValueError(f"Task {task_id} not found")
    return _row_to_dict(row)


def delete_task(task_id: int) -> dict:
    """Delete a task and return confirmation."""
    conn = _get_connection()
    
    # Check if exists first
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        conn.close()
        raise ValueError(f"Task {task_id} not found")
    
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    
    return {"deleted": True, "id": task_id}