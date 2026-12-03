"""
logic.py - Domain models, input sanitisation, data structures, and business
rules for the Learner Success Desk desktop application.
"""

import csv
from array import array
from datetime import date, datetime, timedelta

# Immutable TUPLE holding core system constants and rule thresholds (Task 2.2)
APP_SETTINGS = ("Learner Success Desk", 60, 14, 500.00, 250.00)
# Positions: 0=Title, 1=Pass Threshold, 2=Follow-Up Offset (Days), 3=Standard Fee, 4=Funded Fee


class Learner:
    """Parent class modelling a Standard learner with controlled quiz mark validation."""

    def __init__(self, learner_id: str, name: str, programme: str, quiz_mark: int, reg_date: date):
        self.learner_id = learner_id
        self.name = name
        self.programme = programme
        self._quiz_mark = 0
        self.quiz_mark = quiz_mark  # Invokes property setter to enforce 0-100 range
        self.learner_type = "Standard"
        self.reg_date = reg_date

    @property
    def quiz_mark(self) -> int:
        return self._quiz_mark

    @quiz_mark.setter
    def quiz_mark(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or not (0 <= value <= 100):
            raise ValueError("Quiz mark must be an integer between 0 and 100 inclusive.")
        self._quiz_mark = value

    def calculate_fee(self) -> float:
        """Computes the full tuition fee for a Standard learner."""
        return float(APP_SETTINGS[3])

    def get_outcome(self) -> str:
        """Evaluates whether the learner achieved PASS or AT RISK status."""
        return "PASS" if self.quiz_mark >= APP_SETTINGS[1] else "AT RISK"

    def get_followup_date(self) -> date:
        """Determines the scheduled follow-up date (14 days after registration)."""
        return self.reg_date + timedelta(days=APP_SETTINGS[2])

    def to_dict(self) -> dict:
        """Exports the learner attributes and computed values as a dictionary."""
        return {
            "learner_id": self.learner_id,
            "learner_name": self.name,
            "programme": self.programme,
            "quiz_mark": self.quiz_mark,
            "learner_type": self.learner_type,
            "registration_date": self.reg_date.isoformat(),
            "followup_date": self.get_followup_date().isoformat(),
            "outcome": self.get_outcome(),
            "fee": self.calculate_fee(),
        }


class FundedLearner(Learner):
    """Child class modelling a Funded learner eligible for the reduced fee."""

    def __init__(self, learner_id: str, name: str, programme: str, quiz_mark: int, reg_date: date):
        super().__init__(learner_id, name, programme, quiz_mark, reg_date)
        self.learner_type = "Funded"

    def calculate_fee(self) -> float:
        """Overrides parent fee calculation to apply the funded learner rate."""
        return float(APP_SETTINGS[4])


def create_learner_object(
    learner_id: str, name: str, programme: str, quiz_mark: int, learner_type: str, reg_date: date
) -> Learner:
    """Instantiates and returns either a FundedLearner or standard Learner object."""
    if learner_type == "Funded":
        return FundedLearner(learner_id, name, programme, quiz_mark, reg_date)
    return Learner(learner_id, name, programme, quiz_mark, reg_date)


def validate_and_normalise_row(raw_row: dict) -> tuple[bool, object]:
    """
    Reusable Function 1: Strips leading/trailing spaces, verifies data types and rules,
    and returns (True, Learner_Instance) or (False, Rejection_Reason).
    """
    try:
        learner_id = str(raw_row.get("learner_id", "")).strip()
        name = str(raw_row.get("learner_name", "")).strip()
        programme = str(raw_row.get("programme", "")).strip()
        mark_str = str(raw_row.get("quiz_mark", "")).strip()
        l_type_raw = str(raw_row.get("learner_type", "")).strip().title()
        date_str = str(raw_row.get("registration_date", "")).strip()

        if not learner_id or not name or not programme:
            return False, "Blank required field detected (ID, Name, or Programme)."

        if l_type_raw not in ("Standard", "Funded"):
            return False, f"Unrecognised learner type '{l_type_raw}'. Expected Standard or Funded."

        # Ensure quiz mark converts cleanly to a whole integer
        try:
            mark_val = int(mark_str)
        except ValueError:
            return False, f"Quiz mark '{mark_str}' is not a valid integer."

        if not (0 <= mark_val <= 100):
            return False, f"Quiz mark {mark_val} falls outside the allowed 0–100 range."

        # Parse ISO date string (YYYY-MM-DD)
        try:
            parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            return False, f"Malformed date '{date_str}'. Required format is YYYY-MM-DD."

        learner_obj = create_learner_object(
            learner_id, name, programme, mark_val, l_type_raw, parsed_date
        )
        return True, learner_obj

    except Exception as exc:
        return False, f"Validation failed unexpectedly: {exc}"


def calculate_summary_metrics(records: list[dict]) -> dict:
    """
    Reusable Function 2: Aggregates pass/risk counts, unique programmes,
    integer array totals, and cumulative fees from validated learner records.
    """
    pass_count = 0
    at_risk_count = 0
    total_fees = 0.0
    distinct_programmes = set()  # SET storing unique programme names (Task 2.2)
    marks_array = array("i")     # Typed integer array for quiz marks (Task 2.2)

    for rec in records:
        mark = int(rec["quiz_mark"])
        marks_array.append(mark)

        # Conditional classification loop (Task 2.3)
        if mark >= APP_SETTINGS[1]:
            pass_count += 1
        elif mark >= 0:
            at_risk_count += 1
        else:
            pass

        distinct_programmes.add(rec["programme"])

        # Calculate fee polymorphically via Learner / FundedLearner instance
        l_type = rec["learner_type"]
        reg_d = date.fromisoformat(rec["registration_date"])
        obj = create_learner_object(
            rec["learner_id"], rec["learner_name"], rec["programme"], mark, l_type, reg_d
        )
        total_fees += obj.calculate_fee()

    return {
        "total_valid": len(records),
        "pass_count": pass_count,
        "at_risk_count": at_risk_count,
        "distinct_programmes": sorted(distinct_programmes),
        "total_fees": total_fees,
        "marks_count": len(marks_array),
        "marks_sum": sum(marks_array),
    }


def process_starter_csv(filepath: str) -> tuple[list[dict], list[str]]:
    """Parses learners.csv with csv.DictReader, returning sorted valid dicts and rejection notes."""
    accepted_records = []
    rejected_logs = []
    seen_ids = set()

    try:
        with open(filepath, mode="r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            for row_num, row in enumerate(reader, start=2):
                is_valid, result = validate_and_normalise_row(row)
                if is_valid:
                    record_dict = result.to_dict()
                    if record_dict["learner_id"] in seen_ids:
                        rejected_logs.append(
                            f"Line {row_num}: Duplicate learner ID '{record_dict['learner_id']}' ignored."
                        )
                    else:
                        seen_ids.add(record_dict["learner_id"])
                        accepted_records.append(record_dict)
                else:
                    rejected_logs.append(f"Line {row_num}: {result}")
    except FileNotFoundError:
        rejected_logs.append(f"Missing file: Could not locate '{filepath}'.")
    except Exception as exc:
        rejected_logs.append(f"Error reading CSV: {exc}")

    # Sort valid records ascending by learner_id (Task 2.2)
    accepted_records.sort(key=lambda item: item["learner_id"])
    return accepted_records, rejected_logs

