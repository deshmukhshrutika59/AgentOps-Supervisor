# agentops_supervisor/memory/memory_db.py

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "memory.db")


def init_memory_db():
    """Create table if it doesn't exist (idempotent)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task TEXT,
            answer TEXT,
            task_type TEXT,
            task_embedding BLOB,
            answer_embedding BLOB,
            created_at TEXT
        )
    """)

    # 🆕 NEW: evaluation history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS evaluation_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task TEXT,
            original_score REAL,
            improved_score REAL,
            delta REAL,
            is_improved INTEGER,
            original_critic_json TEXT,
            improved_critic_json TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()


def insert_memory(task: str, answer: str, task_type: str,
                  task_embedding: bytes, answer_embedding: bytes):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    created_at = datetime.utcnow().isoformat()
    cursor.execute(
        """
        INSERT INTO memory (
            task, answer, task_type, task_embedding, answer_embedding, created_at
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        (task, answer, task_type, task_embedding, answer_embedding, created_at)
    )
    conn.commit()
    conn.close()


def fetch_all_memory():
    """
    Returns list of rows:
      (task, answer, task_type, task_embedding, answer_embedding)
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT task, answer, task_type, task_embedding, answer_embedding
        FROM memory
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows

# 🆕 NEW: store before/after evaluation result
def insert_evaluation(
    task: str,
    original_score: float,
    improved_score: float,
    delta: float,
    is_improved: bool,
    original_critic_json: str,
    improved_critic_json: str
):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    created_at = datetime.utcnow().isoformat()

    cursor.execute(
        """
        INSERT INTO evaluation_history (
            task,
            original_score,
            improved_score,
            delta,
            is_improved,
            original_critic_json,
            improved_critic_json,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            task,
            original_score,
            improved_score,
            delta,
            1 if is_improved else 0,
            original_critic_json,
            improved_critic_json,
            created_at,
        )
    )

    conn.commit()
    conn.close()


def cleanup_old_memories(days: int = 90):
    """Delete memories older than N days (optional helper)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        DELETE FROM memory
        WHERE datetime(created_at) < datetime('now', ?)
    """, (f'-{days} days',))
    conn.commit()
    conn.close()
