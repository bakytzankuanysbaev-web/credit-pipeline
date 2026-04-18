from utils.helpers import get_db


def init_db():
    conn = get_db()
    conn.executescript("""

        CREATE TABLE IF NOT EXISTS loan_applications (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            client_iin     TEXT    NOT NULL,
            client_name    TEXT    NOT NULL,
            amount         REAL    NOT NULL,
            term_months    INTEGER NOT NULL,
            monthly_income REAL    NOT NULL,
            status         TEXT    NOT NULL DEFAULT 'NEW',
            created_at     TEXT    NOT NULL,
            updated_at     TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS scoring_results (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER NOT NULL,
            score          INTEGER NOT NULL,
            debt_ratio     REAL    NOT NULL,
            decision       TEXT    NOT NULL,
            reason         TEXT,
            created_at     TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS aml_results (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER NOT NULL,
            is_suspicious  INTEGER NOT NULL DEFAULT 0,
            risk_level     TEXT    NOT NULL,
            flags          TEXT,
            created_at     TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS credit_decisions (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER NOT NULL,
            decision       TEXT    NOT NULL,
            approved_amount REAL,
            interest_rate  REAL,
            reason         TEXT,
            created_at     TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS event_log (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER NOT NULL,
            service        TEXT    NOT NULL,
            event          TEXT    NOT NULL,
            details        TEXT,
            created_at     TEXT    NOT NULL
        );

    """)
    conn.commit()
    conn.close()
    print("✅ База данных создана")