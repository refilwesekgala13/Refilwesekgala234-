from array import array
import csv
from datetime import datetime, timedelta
import os
import zipfile

# Fixed tuple of application rules/settings (Pass mark, Standard fee, Funded fee, Follow-up days)
APP_RULES = (60, 500.00, 250.00, 14)


class Learner:
    """Base class representing a Standard learner with validated quiz mark."""

    def __init__(self, learner_id: str, name: str, programme: str, quiz_mark: int, registration_date: str):
        self.learner_id = learner_id
        self.name = name
        self.programme = programme
        self._quiz_mark = 0
        self.quiz_mark = quiz_mark  # Uses property setter for validation
        self.registration_date = registration_date
        self.learner_type = "Standard"

    @property
    def quiz_mark(self) -> int:
        return self._quiz_mark

    @quiz_mark.setter
    def quiz_mark(self, value: int) -> None:
        if not isinstance(value, int) or not (0 <= value <= 100):
            raise ValueError("Quiz mark must be a whole number from 0 to 100.")
        self._quiz_mark = value

    def calculate_fee(self) -> float:
        """Return standard learner fee."""
        return APP_RULES[1]

    def get_status(self) -> str:
        """Determine PASS or AT RISK status based on pass threshold."""
        return "PASS" if self.quiz_mark >= APP_RULES[0] else "AT RISK"

    def calculate_followup_date(self) -> str:
        """Calculate registration date plus 14 days."""
        reg_dt = datetime.strptime(self.registration_date, "%Y-%m-%d").date()
        followup_dt = reg_dt + timedelta(days=APP_RULES[3])
        return followup_dt.strftime("%Y-%m-%d")

    def to_dict(self) -> dict:
        """Convert learner object into a structured dictionary."""
        return {
            "learner_id": self.learner_id,
            "name": self.name,
            "programme": self.programme,
            "quiz_mark": self.quiz_mark,
            "learner_type": self.learner_type,
            "registration_date": self.registration_date,
            "followup_date": self.calculate_followup_date(),
            "status": self.get_status(),
            "fee": self.calculate_fee(),
        }


class FundedLearner(Learner):
    """Subclass representing a Funded learner with overridden fee calculation."""

    def __init__(self, learner_id: str, name: str, programme: str, quiz_mark: int, registration_date: str):
        super().__init__(learner_id, name, programme, quiz_mark, registration_date)
        self.learner_type = "Funded"

    def calculate_fee(self) -> float:
        """Override fee calculation for funded learners."""
        return APP_RULES[2]


def validate_and_normalise_record(raw_row: dict) -> tuple[bool, Learner | str]:
    """
    Clean whitespace, validate types/ranges, and instantiate the appropriate Learner object.
    Returns (True, Learner_instance) or (False, error_reason).
    """
    try:
        learner_id = str(raw_row.get("learner_id", "")).strip()
        name = str(raw_row.get("name", "")).strip()
        programme = str(raw_row.get("programme", "")).strip()
        raw_mark = str(raw_row.get("quiz_mark", "")).strip()
        learner_type = str(raw_row.get("learner_type", "")).strip().title()
        reg_date = str(raw_row.get("registration_date", "")).strip()

        if not learner_id or not name or not programme:
            return False, "Missing required text fields (ID, name, or programme)."

        # Validate whole number integer mark
        try:
            mark_float = float(raw_mark)
            if not mark_float.is_integer():
                return False, f"Quiz mark '{raw_mark}' is not a whole number."
            quiz_mark = int(mark_float)
        except ValueError:
            return False, f"Invalid numeric quiz mark '{raw_mark}'."

        if not (0 <= quiz_mark <= 100):
            return False, f"Quiz mark {quiz_mark} out of range (0-100)."

        # Validate learner type
        if learner_type not in ("Standard", "Funded"):
            return False, f"Invalid learner type '{learner_type}'. Must be Standard or Funded."

        # Validate YYYY-MM-DD date format
        try:
            datetime.strptime(reg_date, "%Y-%m-%d")
        except ValueError:
            return False, f"Invalid date '{reg_date}'. Expected YYYY-MM-DD."

        # Instantiate polymorphic object
        if learner_type == "Funded":
            learner_obj = FundedLearner(learner_id, name, programme, quiz_mark, reg_date)
        else:
            learner_obj = Learner(learner_id, name, programme, quiz_mark, reg_date)

        return True, learner_obj

    except Exception as exc:
        return False, f"Validation error: {exc}"


def calculate_summary_metrics(records: list[dict]) -> dict:
    """
    Compute PASS/AT RISK counts, distinct programmes, integer mark array stats,
    and total fees using loops and conditionals.
    """
    pass_count = 0
    at_risk_count = 0
    total_fees = 0.0
    distinct_programmes = set()
    marks_array = array("i")  # Signed integer array for validated quiz marks

    for rec in records:
        mark = int(rec["quiz_mark"])
        marks_array.append(mark)
        distinct_programmes.add(rec["programme"])
        total_fees += float(rec["fee"])

        if rec["status"] == "PASS":
            pass_count += 1
        elif rec["status"] == "AT RISK":
            at_risk_count += 1

    # Demonstrate sorting accepted records by learner_id
    sorted_records = sorted(records, key=lambda r: r["learner_id"])

    return {
        "sorted_records": sorted_records,
        "pass_count": pass_count,
        "at_risk_count": at_risk_count,
        "distinct_programmes": distinct_programmes,
        "total_fees": total_fees,
        "marks_count": len(marks_array),
        "marks_sum": sum(marks_array),
    }


def import_csv_data(csv_path: str) -> tuple[list[dict], list[str]]:
    """Read learners.csv via DictReader, returning accepted record dicts and rejection reasons."""
    accepted_records = []
    rejected_reasons = []

    if not os.path.exists(csv_path):
        rejected_reasons.append(f"Starter file '{csv_path}' not found.")
        return accepted_records, rejected_reasons

    try:
        with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            for row_num, row in enumerate(reader, start=2):
                is_valid, result = validate_and_normalise_record(row)
                if is_valid:
                    # Polymorphic call: calculate_fee() runs on Learner or FundedLearner
                    accepted_records.append(result.to_dict())
                else:
                    rejected_reasons.append(f"Row {row_num} ({row.get('learner_id', 'UNKNOWN')}): {result}")
    except (OSError, csv.Error) as exc:
        rejected_reasons.append(f"CSV read error: {exc}")

    return accepted_records, rejected_reasons


def generate_report_and_backup(
    records: list[dict],
    rejected_reasons: list[str],
    report_path: str = "report.txt",
    zip_path: str = "backup.zip",
) -> str:
    """Write report.txt, verify by reading back, append summary line, and zip to backup.zip."""
    metrics = calculate_summary_metrics(records)
    formatted_fees = f"R{metrics['total_fees']:,.2f}".replace(",", " ")

    lines = [
        "====================================================",
        "        LEARNER SUCCESS DESK - SUMMARY REPORT       ",
        "====================================================",
        f"Valid Records Imported : {len(records)}",
        f"Rejected Records       : {len(rejected_reasons)}",
        f"PASS Learners          : {metrics['pass_count']}",
        f"AT RISK Learners       : {metrics['at_risk_count']}",
        f"Distinct Programmes    : {', '.join(sorted(metrics['distinct_programmes'])) or 'None'}",
        f"Validated Marks Count  : {metrics['marks_count']} (Sum: {metrics['marks_sum']})",
        f"Total Accepted Fees    : {formatted_fees}",
        "----------------------------------------------------",
        "REJECTED RECORD LOG:",
    ]

    if rejected_reasons:
        lines.extend(f" - {reason}" for reason in rejected_reasons)
    else:
        lines.append(" - None")

    lines.append("----------------------------------------------------")

    try:
        # Write initial report
        with open(report_path, mode="w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

        # Read back to confirm existence and append final summary line
        if os.path.exists(report_path):
            with open(report_path, mode="r", encoding="utf-8") as f:
                _ = f.read()
            with open(report_path, mode="a", encoding="utf-8") as f:
                f.write(
                    f"FINAL SUMMARY: {len(records)} active learners | "
                    f"PASS={metrics['pass_count']} | AT RISK={metrics['at_risk_count']} | "
                    f"Total Fees={formatted_fees}\n"
                )

        # Create backup.zip containing report.txt
        with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(report_path, arcname=os.path.basename(report_path))

        return f"Report saved to '{report_path}' and archived in '{zip_path}'."
    except OSError as exc:
        return f"File/Archive error: {exc}"
    
