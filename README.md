

---

### 6. `README.md` (Architecture, Error Plan, Git Log & Verification)
```markdown
# Learner Success Desk (Paper A)

## 1. System Flow & Architecture
`learners.csv` (Input) 
  → **Validation & Normalisation** (`logic.py`: trims whitespace, checks whole integer 0–100, validates `Standard`/`Funded` and `YYYY-MM-DD`) 
  → **Calculations & OOP** (`Learner` & `FundedLearner` polymorphic fee calculation, `PASS`/`AT RISK` classification, `registration_date + 14 days`) 
  → **SQLite Storage** (`database.py`: `learner.db` with `INSERT OR IGNORE` seeding, parameterised CRUD, and rollback protection) 
  → **GUI, Report & Mini-Game** (`app.py`: Tkinter CRUD table, `report.txt` + `backup.zip`, and Learning Break 1–5 guessing game).

## 2. Two Foreseeable Errors & Mitigations
1. **Non-numeric or out-of-range quiz marks (e.g., `"abc"`, `75.5`, or `105`):** Mitigated in `validate_and_normalise_record()` and `Learner.quiz_mark` setter by enforcing whole integers in `0..100`, skipping bad CSV rows with reasons, and showing friendly GUI warnings instead of crashing.
2. **Duplicate primary keys or database constraint violations:** Mitigated in `database.py` using `INSERT OR IGNORE` during starter CSV seeding, catching `sqlite3.IntegrityError` with `conn.rollback()`, and closing connections inside `finally` blocks.

## 3. Local Git History (`git log --oneline`)
*(Run the Git commands below in your VS Code terminal and paste your actual output here)*
```text
a1b2c3d Complete GUI, SQLite CRUD, reporting, mini-game, and offline API module
e4f5g6h Initial project setup with starter CSV and core validation logic
