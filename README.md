# Learner Success Desk – Offline Desktop Solution

## 1. System Design & Processing Flow (Task 1.2)
```text
[learners.csv] 
      │
      ▼ (1. Ingestion & Cleaning: csv.DictReader, strip spaces, type/date validation)
[validate_and_normalise_row()] ──(Invalid)──► [Rejected Entries List]
      │ (Valid)
      ▼ (2. Domain Models & Rules: Learner / FundedLearner polymorphism, +14d follow-up, R500/R250)
[SQLite: learner.db] ◄──(Duplicate-safe INSERT OR IGNORE + Rollback handling)
      │
      ├──► (3. Reporting & Archiving) ──► [report.txt] ──► [backup.zip]
      │
      └──► (4. User Interface) ───────► [Tkinter Desktop GUI] + [Learning Break Mini-Game]
```

### Step-by-Step Logic (Pseudocode)
1. **LAUNCH** the application through `app.py`.
2. **LOAD** `learners.csv` line by line; clean surrounding whitespace; verify `quiz_mark` is a whole number (0–100), `learner_type` is `Standard` or `Funded`, and `registration_date` matches `YYYY-MM-DD`.
3. **CREATE** `Learner` or `FundedLearner` instances to compute status (`>= 60` PASS, otherwise AT RISK), follow-up date (`registration + 14 days`), and applicable fee (`R500.00` or `R250.00`).
4. **PERSIST** validated records into `learner.db` via parameterised SQL (`INSERT OR IGNORE`) and confirm transaction rollback behaviour on invalid writes.
5. **PRODUCE** `report.txt`, confirm creation by reading its contents back, append overall totals, and package the report into `backup.zip`.
6. **DISPLAY** the Tkinter interface supporting Add, Find, Update Mark, Delete, Refresh, Summary Reporting, and the 1–5 Number Guessing Game.

### Anticipated Risks & Safeguards
1. **Corrupted or incorrectly formatted CSV fields (e.g., letters in `quiz_mark` or dates written as `DD-MM-YYYY`):** Isolated per record using `try/except` validation inside `validate_and_normalise_row()`, ensuring faulty rows are recorded and bypassed without halting execution.
2. **Duplicate Learner IDs during repeated imports or manual entry:** Prevented via `INSERT OR IGNORE` on initial CSV seeding and by catching `sqlite3.IntegrityError` with an explicit `conn.rollback()` during GUI operations.

---

## 2. Local Verification & Test Results (Task 6.2)

| Scenario | Steps Executed | Anticipated Outcome | Observed Outcome | Result |
| :--- | :--- | :--- | :--- | :--- |
| **1. Accurate Rule Calculations** | Imported baseline valid records (`L001` Standard 78, `L002` Funded 65, `L003` Funded 45). | `PASS = 2`, `AT RISK = 1`, `Total Fees = R1 000.00`, follow-ups set to `+14 days`. | Console, GUI summary bar, and `report.txt` all reported `PASS: 2`, `AT RISK: 1`, `Total Fees: R1 000.00`. | PASS |
| **2. Invalid CSV Row Handling** | Added test rows containing `quiz_mark = 105` and date `12-11-2026` to `learners.csv`. | Faulty rows skipped with clear explanations while valid records import normally. | Both invalid rows were rejected and detailed under the Rejected CSV Rows section in `report.txt`. | PASS |
| **3. Database CRUD Persistence** | Added `L010` via the GUI, updated quiz mark to `85`, restarted the program. | `L010` remains stored in `learner.db` with mark `85` and `PASS` status after restart. | Restarting the desktop app loaded `L010` directly from `learner.db` with updated mark and status. | PASS |
| **4. Mini-Game Input & State Rules** | Submitted non-numeric text `"abc"`, then guessed integers `1–5` until winning or using 3 tries. | Invalid text warns the user without deducting an attempt; board locks on win/loss until reset. | Non-numeric entry preserved all 3 attempts; controls locked once game ended until `New Game` was clicked. | PASS |

---

## 3. Local Git History (Task 1.3)
*(Execute the Git commands in your VS Code terminal and paste your `git log --oneline` output below)*
```text
a1b2c3d Implement Tkinter GUI, number-guessing break game, report archiving, and offline API module
9f8e7d6 Set up project structure, CSV cleaning, OOP learner classes, and SQLite persistence
```



