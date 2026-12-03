
"""
database.py - SQLite storage manager for the Learner Success Desk.
Provides table setup, duplicate-safe CSV seeding, parameterised CRUD queries,
and a deliberate transaction rollback check.
"""

import sqlite3
from datetime import date
from logic import create_learner_object

DB_NAME = "learner.db"


def get_connection(db_path: str = DB_NAME) -> sqlite3.Connection:
    """Creates and returns a SQLite connection configured with dictionary-style row access."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def initialise_database(db_path: str = DB_NAME) -> None:
    """Builds the learners table on startup if it is not yet present."""
    conn = None
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS learners (
                learner_id TEXT PRIMARY KEY,
                learner_name TEXT NOT NULL,
                programme TEXT NOT NULL,
                quiz_mark INTEGER NOT NULL CHECK(quiz_mark >= 0 AND quiz_mark <= 100),
                learner_type TEXT NOT NULL CHECK(learner_type IN ('Standard', 'Funded')),
                registration_date TEXT NOT NULL,
                followup_date TEXT NOT NULL,
                outcome TEXT NOT NULL,
                fee REAL NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        if conn:
            conn.close()


def seed_starter_records(records: list[dict], db_path: str = DB_NAME) -> int:
    """
    Populates the database with initial CSV records while ignoring existing IDs
    to prevent duplicates across restarts. Returns count of newly added rows.
    """
    conn = None
    inserted = 0
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        sql = """
            INSERT OR IGNORE INTO learners (
                learner_id, learner_name, programme, quiz_mark,
                learner_type, registration_date, followup_date, outcome, fee
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        for rec in records:
            cursor.execute(
                sql,
                (
                    rec["learner_id"],
                    rec["learner_name"],
                    rec["programme"],
                    rec["quiz_mark"],
                    rec["learner_type"],
                    rec["registration_date"],
                    rec["followup_date"],
                    rec["outcome"],
                    rec["fee"],
                ),
            )
            inserted += cursor.rowcount
        conn.commit()
        return inserted
    except sqlite3.Error:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()


def demonstrate_transaction_rollback(db_path: str = DB_NAME) -> str:
    """
    Runs a controlled failing write operation to confirm that SQLite
    rolls back cleanly without corrupting stored records (Task 3.2).
    """
    conn = None
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("BEGIN TRANSACTION")
        # Deliberately violate CHECK(quiz_mark <= 100) to trigger rollback
        cursor.execute(
            """
            INSERT INTO learners (
                learner_id, learner_name, programme, quiz_mark,
                learner_type, registration_date, followup_date, outcome, fee
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("TEMP_ROLLBACK", "Rollback Check", "QA", 999, "Standard", "2026-01-01", "2026-01-15", "PASS", 500.0),
        )
        conn.commit()
        return "Unexpected commit occurred."
    except sqlite3.Error as err:
        if conn:
            conn.rollback()
        return f"Transaction rollback confirmed after constraint violation: {err}"
    finally:
        if conn:
            conn.close()


def insert_learner(record: dict, db_path: str = DB_NAME) -> tuple[bool, str]:
    """Saves a single learner record using a parameterised SQL INSERT statement."""
    conn = None
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO learners (
                learner_id, learner_name, programme, quiz_mark,
                learner_type, registration_date, followup_date, outcome, fee
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["learner_id"],
                record["learner_name"],
                record["programme"],
                record["quiz_mark"],
                record["learner_type"],
                record["registration_date"],
                record["followup_date"],
                record["outcome"],
                record["fee"],
            ),
        )
        conn.commit()
        return True, f"Saved learner '{record['learner_id']}' to database."
    except sqlite3.IntegrityError:
        if conn:
            conn.rollback()
        return False, f"Duplicate ID: Learner '{record['learner_id']}' is already registered."
    except sqlite3.Error as exc:
        if conn:
            conn.rollback()
        return False, f"SQLite insert error: {exc}"
    finally:
        if conn:
            conn.close()


def fetch_all_learners(db_path: str = DB_NAME) -> list[dict]:
    """Queries and returns all saved learner records sorted by ID."""
    conn = None
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM learners ORDER BY learner_id ASC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        if conn:
            conn.close()


def find_learner_by_id(learner_id: str, db_path: str = DB_NAME) -> dict | None:
    """Looks up a specific learner record via parameterised SELECT."""
    conn = None
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM learners WHERE learner_id = ?", (learner_id.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        if conn:
            conn.close()


def update_learner_mark(learner_id: str, new_mark: int, db_path: str = DB_NAME) -> tuple[bool, str]:
    """Modifies a learner's quiz mark and updates their PASS/AT RISK classification."""
    conn = None
    try:
        existing = find_learner_by_id(learner_id, db_path)
        if not existing:
            return False, f"Cannot update: Learner '{learner_id}' does not exist."

        reg_d = date.fromisoformat(existing["registration_date"])
        learner_obj = create_learner_object(
            existing["learner_id"],
            existing["learner_name"],
            existing["programme"],
            new_mark,
            existing["learner_type"],
            reg_d,
        )
        new_outcome = learner_obj.get_outcome()

        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE learners SET quiz_mark = ?, outcome = ? WHERE learner_id = ?",
            (new_mark, new_outcome, learner_id.strip()),
        )
        conn.commit()
        return True, f"Updated '{learner_id}': New Mark = {new_mark} ({new_outcome})."
    except ValueError as ve:
        return False, str(ve)
    except sqlite3.Error as exc:
        if conn:
            conn.rollback()
        return False, f"SQLite update error: {exc}"
    finally:
        if conn:
            conn.close()


def delete_learner(learner_id: str, db_path: str = DB_NAME) -> tuple[bool, str]:
    """Removes a learner record from SQLite using a parameterised DELETE query."""
    conn = None
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM learners WHERE learner_id = ?", (learner_id.strip(),))
        conn.commit()
        if cursor.rowcount == 0:
            return False, f"Cannot delete: Learner '{learner_id}' was not found."
        return True, f"Removed learner '{learner_id}' from database."
    except sqlite3.Error as exc:
        if conn:
            conn.rollback()
        return False, f"SQLite delete error: {exc}"
    finally:
        if conn:
            conn.close()



