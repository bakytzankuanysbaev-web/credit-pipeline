import sqlite3
from datetime import datetime
from utils.config import DATABASE_URL  # ← берём из конфига


def get_db():
    conn = sqlite3.connect(DATABASE_URL)  # ← не захардкожено
    conn.row_factory = sqlite3.Row
    return conn


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log_event(application_id, service, event, details=""):
    conn = get_db()
    conn.execute(
        "INSERT INTO event_log "
        "(application_id, service, event, details, created_at) "
        "VALUES (?,?,?,?,?)",
        (application_id, service, event, details, now())
    )
    conn.commit()
    conn.close()