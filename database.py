import sqlite3
from datetime import datetime

DB_NAME = "schedule.db"


def get_connection():
    """
    Creates a connection to the SQLite database.
    If schedule.db does not exist, SQLite will create it automatically.
    """
    return sqlite3.connect(DB_NAME)


def create_tasks_table():
    """
    Creates the tasks table if it does not already exist.
    Also makes sure newer columns are added if the table already exists.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            task_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            category TEXT,
            priority TEXT,
            reminder_minutes INTEGER,
            status TEXT DEFAULT 'Pending',
            created_at TEXT
        )
        """
    )

    conn.commit()
    conn.close()

    add_missing_columns()
    create_app_state_table()


def add_missing_columns():
    """
    Adds new columns safely if they do not already exist.
    This is useful because we are improving the app step by step.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(tasks)")
    existing_columns = [column[1] for column in cursor.fetchall()]

    if "reminder_sent" not in existing_columns:
        cursor.execute(
            """
            ALTER TABLE tasks
            ADD COLUMN reminder_sent INTEGER DEFAULT 0
            """
        )

    conn.commit()
    conn.close()


def create_app_state_table():
    """
    Creates a small table for storing app-level settings/state.

    Example:
    - last_daily_summary_sent_date
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS app_state (
            key TEXT PRIMARY KEY,
            value TEXT
        )
        """
    )

    conn.commit()
    conn.close()


def get_app_state(key, default=None):
    """
    Gets a stored app state value.
    """
    create_app_state_table()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT value
        FROM app_state
        WHERE key = ?
        """,
        (key,),
    )

    row = cursor.fetchone()
    conn.close()

    if row:
        return row[0]

    return default


def set_app_state(key, value):
    """
    Saves or updates an app state value.
    """
    create_app_state_table()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO app_state (key, value)
        VALUES (?, ?)
        ON CONFLICT(key)
        DO UPDATE SET value = excluded.value
        """,
        (key, value),
    )

    conn.commit()
    conn.close()


def add_task(title, task_date, start_time, end_time, category, priority, reminder_minutes):
    """
    Adds a new task into the database.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO tasks (
            title, task_date, start_time, end_time,
            category, priority, reminder_minutes, status, created_at, reminder_sent
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            title,
            task_date,
            start_time,
            end_time,
            category,
            priority,
            reminder_minutes,
            "Pending",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            0,
        ),
    )

    conn.commit()
    conn.close()


def get_tasks_by_date(task_date):
    """
    Gets all tasks for a selected date.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title, task_date, start_time, end_time,
               category, priority, reminder_minutes, status
        FROM tasks
        WHERE task_date = ?
        ORDER BY start_time
        """,
        (task_date,),
    )

    tasks = cursor.fetchall()
    conn.close()
    return tasks


def get_all_tasks():
    """
    Gets all tasks from the database.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title, task_date, start_time, end_time,
               category, priority, reminder_minutes, status
        FROM tasks
        ORDER BY task_date, start_time
        """
    )

    tasks = cursor.fetchall()
    conn.close()
    return tasks


def delete_task(task_id):
    """
    Deletes a task using its ID.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

    conn.commit()
    conn.close()


def mark_task_completed(task_id):
    """
    Marks a task as completed.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE tasks
        SET status = 'Completed'
        WHERE id = ?
        """,
        (task_id,),
    )

    conn.commit()
    conn.close()


def search_tasks_by_title(title_keyword, task_date=None):
    """
    Searches tasks by title.
    If task_date is provided, search only within that date.
    """
    conn = get_connection()
    cursor = conn.cursor()

    search_pattern = f"%{title_keyword}%"

    if task_date:
        cursor.execute(
            """
            SELECT id, title, task_date, start_time, end_time,
                   category, priority, reminder_minutes, status
            FROM tasks
            WHERE LOWER(title) LIKE LOWER(?)
            AND task_date = ?
            ORDER BY task_date, start_time
            """,
            (search_pattern, task_date),
        )
    else:
        cursor.execute(
            """
            SELECT id, title, task_date, start_time, end_time,
                   category, priority, reminder_minutes, status
            FROM tasks
            WHERE LOWER(title) LIKE LOWER(?)
            ORDER BY task_date, start_time
            """,
            (search_pattern,),
        )

    tasks = cursor.fetchall()
    conn.close()
    return tasks


def search_tasks_general(keyword):
    """
    Searches tasks by title, category, priority, or status.
    Useful for chatbot search commands like:
    - find gym
    - search job
    - show routine tasks
    """
    conn = get_connection()
    cursor = conn.cursor()

    search_pattern = f"%{keyword}%"

    cursor.execute(
        """
        SELECT id, title, task_date, start_time, end_time,
               category, priority, reminder_minutes, status
        FROM tasks
        WHERE LOWER(title) LIKE LOWER(?)
        OR LOWER(category) LIKE LOWER(?)
        OR LOWER(priority) LIKE LOWER(?)
        OR LOWER(status) LIKE LOWER(?)
        ORDER BY task_date, start_time
        """,
        (search_pattern, search_pattern, search_pattern, search_pattern),
    )

    tasks = cursor.fetchall()
    conn.close()
    return tasks


def get_tasks_by_status(status):
    """
    Gets tasks by status.
    Example: Pending or Completed.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title, task_date, start_time, end_time,
               category, priority, reminder_minutes, status
        FROM tasks
        WHERE LOWER(status) = LOWER(?)
        ORDER BY task_date, start_time
        """,
        (status,),
    )

    tasks = cursor.fetchall()
    conn.close()
    return tasks


def get_tasks_by_category(category):
    """
    Gets tasks by category.
    Example: Routine, Work, Job Hunt, Study.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title, task_date, start_time, end_time,
               category, priority, reminder_minutes, status
        FROM tasks
        WHERE LOWER(category) = LOWER(?)
        ORDER BY task_date, start_time
        """,
        (category,),
    )

    tasks = cursor.fetchall()
    conn.close()
    return tasks


def get_tasks_by_priority(priority):
    """
    Gets tasks by priority.
    Example: Low, Medium, High.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title, task_date, start_time, end_time,
               category, priority, reminder_minutes, status
        FROM tasks
        WHERE LOWER(priority) = LOWER(?)
        ORDER BY task_date, start_time
        """,
        (priority,),
    )

    tasks = cursor.fetchall()
    conn.close()
    return tasks


def get_task_by_id(task_id):
    """
    Gets one task using its ID.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title, task_date, start_time, end_time,
               category, priority, reminder_minutes, status
        FROM tasks
        WHERE id = ?
        """,
        (task_id,),
    )

    task = cursor.fetchone()
    conn.close()
    return task


def update_task_datetime(task_id, new_task_date, new_start_time, new_end_time):
    """
    Updates the date, start time, and end time of an existing task.
    Also resets reminder_sent to 0 so a new reminder can be sent.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE tasks
        SET task_date = ?,
            start_time = ?,
            end_time = ?,
            reminder_sent = 0
        WHERE id = ?
        """,
        (new_task_date, new_start_time, new_end_time, task_id),
    )

    conn.commit()
    conn.close()


def get_tasks_for_reminders(task_date):
    """
    Gets tasks for reminder checking.

    Only returns:
    - tasks for the selected date
    - tasks that are not completed
    - tasks where reminder has not already been sent
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title, task_date, start_time, end_time,
               category, priority, reminder_minutes, status, reminder_sent
        FROM tasks
        WHERE task_date = ?
        AND status != 'Completed'
        AND reminder_sent = 0
        ORDER BY start_time
        """,
        (task_date,),
    )

    tasks = cursor.fetchall()
    conn.close()
    return tasks


def mark_reminder_sent(task_id):
    """
    Marks a task reminder as sent so duplicate emails are not sent again.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE tasks
        SET reminder_sent = 1
        WHERE id = ?
        """,
        (task_id,),
    )

    conn.commit()
    conn.close()