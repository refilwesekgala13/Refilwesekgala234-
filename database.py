


class DatabaseManager:
    """Manages SQLite connections, CRUD operations, and transaction safety."""

    def __init__(self, db_path: str = "learner.db"):
        self.db_path = db_path
        self.init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Create the learners table if it does not exist."""
        conn = None
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS learners (
                    learner_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    programme TEXT NOT NULL,
                    quiz_mark INTEGER NOT NULL CHECK(quiz_mark BETWEEN 0 AND 100),
                    learner_type TEXT NOT NULL CHECK(learner_type IN ('Standard', 'Funded')),
                    registration_date TEXT NOT NULL,
                    followup_date TEXT NOT NULL,
                    status TEXT NOT NULL,
                    fee REAL NOT NULL
                )
            """)
            conn.commit()
        finally:
            if conn:
                conn.close()

    def seed_starter_records(self, records: list[dict]) -> int:
        """Insert valid starter records without duplicating existing IDs."""
        inserted = 0
        conn = None
        try:
            conn = self._connect()
            cursor = conn.cursor()
            for rec in records:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO learners (
                        learner_id, name, programme, quiz_mark,
                        learner_type, registration_date, followup_date, status, fee
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rec["learner_id"],
                        rec["name"],
                        rec["programme"],
                        rec["quiz_mark"],
                        rec["learner_type"],
                        rec["registration_date"],
                        rec["followup_date"],
                        rec["status"],
                        rec["fee"],
                    ),
                )
                if cursor.rowcount > 0:
                    inserted += 1
            conn.commit()
        finally:
            if conn:
                conn.close()
        return inserted

    def demonstrate_transaction_rollback(self) -> str:
        """
        Execute an intentional failed transaction (violating CHECK constraint)
        to prove rollback preserves database integrity.
        """
        conn = None
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("BEGIN")
            # Intentional invalid mark (999) triggers SQLite CHECK constraint failure
            cursor.execute(
                """
                INSERT INTO learners (
                    learner_id, name, programme, quiz_mark,
                    learner_type, registration_date, followup_date, status, fee
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("ROLLBACK_TEST", "Test User", "Test", 999, "Standard", "2026-11-01", "2026-11-15", "PASS", 500.0),
            )
            conn.commit()
            return "Unexpected commit."
        except sqlite3.IntegrityError as exc:
            if conn:
                conn.rollback()
            return f"Transaction safely rolled back on integrity error: {exc}"
        finally:
            if conn:
                conn.close()

    def insert_learner(self, record: dict) -> tuple[bool, str]:
        """Insert a single validated learner record."""
        conn = None
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO learners (
                    learner_id, name, programme, quiz_mark,
                    learner_type, registration_date, followup_date, status, fee
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["learner_id"],
                    record["name"],
                    record["programme"],
                    record["quiz_mark"],
                    record["learner_type"],
                    record["registration_date"],
                    record["followup_date"],
                    record["status"],
                    record["fee"],
                ),
            )
            conn.commit()
            return True, f"Learner '{record['learner_id']}' added successfully."
        except sqlite3.IntegrityError:
            if conn:
                conn.rollback()
            return False, f"Learner ID '{record['learner_id']}' already exists."
        except sqlite3.Error as exc:
            if conn:
                conn.rollback()
            return False, f"Database insert failed: {exc}"
        finally:
            if conn:
                conn.close()

    def get_all_learners(self) -> list[dict]:
        """Fetch all saved learner records ordered by ID."""
        conn = None
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM learners ORDER BY learner_id ASC")
            return [dict(row) for row in cursor.fetchall()]
        finally:
            if conn:
                conn.close()

    def find_learner_by_id(self, learner_id: str) -> dict | None:
        """Find a single learner by ID using parameterised SELECT."""
        conn = None
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM learners WHERE learner_id = ?", (learner_id.strip(),))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            if conn:
                conn.close()

    def update_quiz_mark(self, learner_id: str, new_mark: int) -> tuple[bool, str]:
        """Update quiz mark and recalculate PASS/AT RISK status in SQLite."""
        if not isinstance(new_mark, int) or not (0 <= new_mark <= 100):
            return False, "Quiz mark must be a whole number from 0 to 100."

        new_status = "PASS" if new_mark >= APP_RULES[0] else "AT RISK"
        conn = None
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE learners SET quiz_mark = ?, status = ? WHERE learner_id = ?",
                (new_mark, new_status, learner_id.strip()),
            )
            if cursor.rowcount == 0:
                conn.rollback()
                return False, f"Learner ID '{learner_id}' not found."
            conn.commit()
            return True, f"Updated '{learner_id}' mark to {new_mark} ({new_status})."
        except sqlite3.Error as exc:
            if conn:
                conn.rollback()
            return False, f"Database update error: {exc}"
        finally:
            if conn:
                conn.close()

    def delete_learner(self, learner_id: str) -> tuple[bool, str]:
        """Delete a learner record by ID."""
        conn = None
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM learners WHERE learner_id = ?", (learner_id.strip(),))
            if cursor.rowcount == 0:
                conn.rollback()
                return False, f"Learner ID '{learner_id}' not found."
            conn.commit()
            return True, f"Deleted learner '{learner_id}'."
        except sqlite3.Error as exc:
            if conn:
                conn.rollback()
            return False, f"Database delete error: {exc}"
        finally:
            if conn:
                conn.close()
  
