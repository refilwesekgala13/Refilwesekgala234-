"""
app.py - Main application launcher for the Learner Success Desk.
Integrates CSV ingestion, SQLite storage, text/zip reporting,
the Tkinter management dashboard, and the Learning Break mini-game.
"""

import os
import random
import tkinter as tk
from tkinter import messagebox, ttk
import zipfile

from database import (
    delete_learner,
    demonstrate_transaction_rollback,
    fetch_all_learners,
    find_learner_by_id,
    initialise_database,
    insert_learner,
    seed_starter_records,
    update_learner_mark,
)
from logic import (
    APP_SETTINGS,
    calculate_summary_metrics,
    process_starter_csv,
    validate_and_normalise_row,
)

CSV_FILE = "learners.csv"
REPORT_FILE = "report.txt"
BACKUP_ZIP = "backup.zip"


def format_currency(amount: float) -> str:
    """Formats a float as South African Rand with space thousands separator (R1 000.00)."""
    formatted = f"{amount:,.2f}".replace(",", " ")
    return f"R{formatted}"


def generate_report_and_backup(
    valid_starter: list[dict], rejected_logs: list[str], db_records: list[dict]
) -> None:
    """
    Creates report.txt, reads it back to confirm disk presence, appends a closing
    summary line, and compresses the report into backup.zip (Task 3.3).
    """
    starter_stats = calculate_summary_metrics(valid_starter)
    db_stats = calculate_summary_metrics(db_records)

    lines = [
        "============================================================",
        f"{APP_SETTINGS[0].upper()} - OPERATIONS & SUMMARY REPORT",
        "============================================================",
        f"Valid Starter Rows   : {len(valid_starter)}",
        f"Rejected Starter Rows: {len(rejected_logs)}",
        "",
        "--- STARTER CSV METRICS ---",
        f"PASS Count       : {starter_stats['pass_count']}",
        f"AT RISK Count    : {starter_stats['at_risk_count']}",
        f"Unique Programmes: {', '.join(starter_stats['distinct_programmes']) or 'None'}",
        f"Marks Array Size : {starter_stats['marks_count']} (Total Marks: {starter_stats['marks_sum']})",
        f"Starter Total Fee: {format_currency(starter_stats['total_fees'])}",
        "",
        "--- ACTIVE DATABASE METRICS ---",
        f"Saved Learner Count: {db_stats['total_valid']}",
        f"PASS Count         : {db_stats['pass_count']}",
        f"AT RISK Count      : {db_stats['at_risk_count']}",
        f"Active Total Fees  : {format_currency(db_stats['total_fees'])}",
        "",
        "--- REJECTED CSV RECORDS LOG ---",
    ]
    if rejected_logs:
        lines.extend(rejected_logs)
    else:
        lines.append("No rejected rows.")

    try:
        # Step 1: Write report content
        with open(REPORT_FILE, mode="w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

        # Step 2: Verify file creation by reading it back
        if not os.path.exists(REPORT_FILE):
            raise FileNotFoundError("Verification failed: report.txt not found on disk.")
        with open(REPORT_FILE, mode="r", encoding="utf-8") as f:
            _ = f.read()

        # Step 3: Append closing summary line
        with open(REPORT_FILE, mode="a", encoding="utf-8") as f:
            f.write(
                f"\nCLOSING SUMMARY: {db_stats['total_valid']} active learners verified | "
                f"Cumulative Fees = {format_currency(db_stats['total_fees'])}\n"
            )

        # Step 4: Archive report.txt into backup.zip
        with zipfile.ZipFile(BACKUP_ZIP, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(REPORT_FILE)

    except OSError as exc:
        print(f"[Storage Warning] Unable to write or zip report: {exc}")


class LearningBreakWindow(tk.Toplevel):
    """Task 5: Embedded Number-Guessing Mini-Game (range 1–5, 3 valid tries)."""

    def __init__(self, parent: tk.Tk):
        super().__init__(parent)
        self.title("Learning Break Challenge (1 - 5)")
        self.geometry("390x240")
        self.resizable(False, False)

        self.secret_number = 1
        self.attempts_left = 3
        self.game_over = False

        tk.Label(
            self,
            text="Find the hidden integer between 1 and 5!",
            font=("Segoe UI", 11, "bold"),
        ).pack(pady=(15, 5))

        self.attempts_var = tk.StringVar()
        tk.Label(self, textvariable=self.attempts_var, font=("Segoe UI", 10)).pack(pady=2)

        input_frame = tk.Frame(self)
        input_frame.pack(pady=10)
        tk.Label(input_frame, text="Enter Guess (1-5):").pack(side=tk.LEFT, padx=5)
        self.guess_entry = tk.Entry(input_frame, width=8, font=("Segoe UI", 11))
        self.guess_entry.pack(side=tk.LEFT, padx=5)
        self.guess_entry.bind("<Return>", lambda _e: self.submit_guess())

        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=5)
        self.guess_btn = tk.Button(btn_frame, text="Check Guess", width=13, command=self.submit_guess)
        self.guess_btn.pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="New Game", width=13, command=self.start_new_game).pack(side=tk.LEFT, padx=5)

        self.feedback_var = tk.StringVar()
        self.feedback_label = tk.Label(
            self, textvariable=self.feedback_var, font=("Segoe UI", 10, "bold"), wraplength=350
        )
        self.feedback_label.pack(pady=12)

        self.start_new_game()

    def start_new_game(self) -> None:
        """Initialises a fresh round with a new random integer from 1 to 5."""
        self.secret_number = random.randint(1, 5)
        self.attempts_left = 3
        self.game_over = False
        self.guess_entry.config(state=tk.NORMAL)
        self.guess_btn.config(state=tk.NORMAL)
        self.guess_entry.delete(0, tk.END)
        self.attempts_var.set(f"Valid attempts left: {self.attempts_left}")
        self.feedback_var.set("Type a whole number from 1 to 5 and press Check Guess.")
        self.feedback_label.config(fg="#1f4e78")
        self.guess_entry.focus_set()

    def submit_guess(self) -> None:
        """Evaluates player input; ignores non-integers or out-of-range numbers without penalty."""
        if self.game_over:
            self.feedback_var.set("Round over. Press 'New Game' to start again.")
            return

        raw_val = self.guess_entry.get().strip()
        self.guess_entry.delete(0, tk.END)

        try:
            guess = int(raw_val)
        except ValueError:
            self.feedback_var.set("Not a valid integer. Enter 1–5 (no attempt deducted).")
            self.feedback_label.config(fg="#b00020")
            return

        if not (1 <= guess <= 5):
            self.feedback_var.set("Number must be between 1 and 5 (no attempt deducted).")
            self.feedback_label.config(fg="#b00020")
            return

        self.attempts_left -= 1
        self.attempts_var.set(f"Valid attempts left: {self.attempts_left}")

        if guess == self.secret_number:
            self.game_over = True
            self.feedback_var.set(f"Spot on! {self.secret_number} is correct — YOU WIN!")
            self.feedback_label.config(fg="#1b5e20")
            self._lock_controls()
        elif self.attempts_left == 0:
            self.game_over = True
            self.feedback_var.set(f"No attempts left — YOU LOST! The number was {self.secret_number}.")
            self.feedback_label.config(fg="#b00020")
            self._lock_controls()
        elif guess < self.secret_number:
            self.feedback_var.set("Too low! Aim higher.")
            self.feedback_label.config(fg="#d84315")
        else:
            self.feedback_var.set("Too high! Aim lower.")
            self.feedback_label.config(fg="#d84315")

    def _lock_controls(self) -> None:
        self.guess_btn.config(state=tk.DISABLED)
        self.guess_entry.config(state=tk.DISABLED)


class LearnerSuccessApp(tk.Tk):
    """Task 4: Primary Tkinter Desktop Window for managing learner records."""

    def __init__(self, starter_valid: list[dict], starter_rejected: list[str]):
        super().__init__()
        self.starter_valid = starter_valid
        self.starter_rejected = starter_rejected

        self.title(f"{APP_SETTINGS[0]} - Offline Desktop Workspace")
        self.geometry("980x620")
        self.minsize(900, 560)

        self._build_ui()
        self.refresh_records()

    def _build_ui(self) -> None:
        # Header Banner with Mini-Game Button
        top_bar = tk.Frame(self, bg="#1f4e78", padx=12, pady=8)
        top_bar.pack(fill=tk.X)

        tk.Label(
            top_bar,
            text=APP_SETTINGS[0],
            fg="white",
            bg="#1f4e78",
            font=("Segoe UI", 14, "bold"),
        ).pack(side=tk.LEFT)

        tk.Button(
            top_bar,
            text="Learning Break Challenge",
            command=self.open_mini_game,
            bg="#ffca28",
            fg="black",
            font=("Segoe UI", 9, "bold"),
            padx=10,
        ).pack(side=tk.RIGHT)

        # Data Entry Section
        form_frame = tk.LabelFrame(self, text="Learner Registration & Edit Fields", padx=10, pady=10)
        form_frame.pack(fill=tk.X, padx=12, pady=8)

        self.id_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.prog_var = tk.StringVar()
        self.mark_var = tk.StringVar()
        self.type_var = tk.StringVar(value="Standard")
        self.date_var = tk.StringVar(value="2026-12-03")

        fields = [
            ("Learner ID:", self.id_var, 0, 0),
            ("Learner Name:", self.name_var, 0, 2),
            ("Programme:", self.prog_var, 0, 4),
            ("Quiz Mark (0-100):", self.mark_var, 1, 0),
            ("Reg Date (YYYY-MM-DD):", self.date_var, 1, 4),
        ]

        for label_text, var, r, c in fields:
            tk.Label(form_frame, text=label_text).grid(row=r, column=c, sticky="e", padx=5, pady=5)
            tk.Entry(form_frame, textvariable=var, width=20).grid(row=r, column=c + 1, sticky="w", padx=5, pady=5)


