import sqlite3
import hashlib
from config import DB_PATH


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS seen_jobs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            job_hash    TEXT UNIQUE NOT NULL,
            title       TEXT,
            company     TEXT,
            location    TEXT,
            url         TEXT,
            source      TEXT,
            seen_at     DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    print("[DB] Initialized.")


def make_hash(title: str, company: str, url: str) -> str:
    """Stable hash to detect duplicates even if URL changes slightly."""
    raw = f"{title.lower().strip()}|{company.lower().strip()}|{url.strip()}"
    return hashlib.md5(raw.encode()).hexdigest()


def is_new_job(job_hash: str) -> bool:
    conn = get_connection()
    row = conn.execute(
        "SELECT 1 FROM seen_jobs WHERE job_hash = ?", (job_hash,)
    ).fetchone()
    conn.close()
    return row is None


def save_job(job: dict):
    """Persist a job so we don't notify about it again."""
    conn = get_connection()
    try:
        conn.execute(
            """INSERT OR IGNORE INTO seen_jobs (job_hash, title, company, location, url, source)
               VALUES (:hash, :title, :company, :location, :url, :source)""",
            job,
        )
        conn.commit()
    finally:
        conn.close()


def clear_db():
    """Delete all records from the seen_jobs table."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM seen_jobs")
        conn.commit()
    finally:
        conn.close()
