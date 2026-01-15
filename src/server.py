from mcp.server.fastmcp import FastMCP
import sqlite3

mcp = FastMCP("stub-server")

DB_PATH = "data/tasks.db"


@mcp.tool()
def ping() -> str:
    """Health check tool for testing to make sure tools can be executed"""
    return "pong"



#Task Manager Tool Definition

@mcp.tool()
def createTODO():
    "A tool to initialize a todo list for the user. Initialize this tool if the user asks you to create a todo list"

    cx = sqlite3.connect(DB_PATH)
    return cx.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    description TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0
                )
            """)

@mcp.tool()
def addTask(description : str):
    "A tool to add a task to the user's to-do list. Pass in the description as the user's description for the task"

    with sqlite3.connect(DB_PATH) as cx:
        cx.row_factory = sqlite3.Row
        return cx.execute(
                    "INSERT INTO tasks (description) VALUES (?)",
                    (description,)
                )

@mcp.tool()
def allTasks():
    """A tool to tell the user all of their current tasks. Process the data into a readable output for the user. Ignore and do not include a task 0 with no description.
        List all the tasks in numerical order starting at task 1.
    """

    cx = sqlite3.connect(DB_PATH)
    rows = cx.execute("SELECT id, description, completed FROM tasks").fetchall()
    return rows

@mcp.tool()
def completeTask(task_id: int):
    "A tool to remove a completed task from the user's to-do list. Do not remove a task unless explicitly instructed to do so."

    cx = sqlite3.connect(DB_PATH)
    return cx.execute(
                "UPDATE tasks SET completed = 1 WHERE id = ?",
                (task_id,)
            )

@mcp.tool()
def removeTask(task_id: int):
    "A tool to remove a task from the user's to-do list. Only remove a task if instructed. Only execute this tool if provided a task number, otherwise prompt the user to provide one."

    with sqlite3.connect(DB_PATH) as cx:
        cx.row_factory = sqlite3.Row
        cursor = cx.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )
        deleted_rows = cursor.rowcount
    return {
        "ok": True,
        "task_id": task_id,
        "deleted": deleted_rows > 0
    }


if __name__ == "__main__":
    mcp.run()