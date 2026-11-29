"""Runs test cases and records steps, expected result, actual result, and Pass/Fail."""

import csv
import traceback
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "docs" / "testing"


@dataclass
class Result:
    case_id: str
    area: str
    title: str
    steps: str
    expected: str
    actual: str
    status: str  # Pass / Fail


class Recorder:
    def __init__(self, suite_name, prefix):
        self.suite_name = suite_name
        self.prefix = prefix
        self.results = []
        self.counter = 0

    def case(self, area, title, steps, expected, fn):
        """Run fn(); it returns (ok, actual_text). An exception counts as a failure."""
        self.counter += 1
        case_id = f"{self.prefix}-{self.counter:03d}"
        try:
            ok, actual = fn()
        except Exception as error:  # a crash is a failed test, with the error kept as evidence
            ok = False
            actual = f"Exception: {type(error).__name__}: {error}"
            traceback.print_exc()
        result = Result(case_id, area, title, steps, expected, str(actual), "Pass" if ok else "Fail")
        self.results.append(result)
        print(f"[{result.status}] {case_id} {title}" + ("" if ok else f"\n        actual: {actual}"))
        return ok

    @property
    def passed(self):
        return sum(r.status == "Pass" for r in self.results)

    @property
    def failed(self):
        return sum(r.status == "Fail" for r in self.results)

    def write(self, basename):
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        csv_path = OUT_DIR / f"{basename}.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["Test ID", "Area", "Title", "Steps", "Expected result", "Actual result", "Status"])
            for r in self.results:
                writer.writerow([r.case_id, r.area, r.title, r.steps, r.expected, r.actual, r.status])
        return csv_path

    def markdown_table(self):
        def cell(text):
            return str(text).replace("|", "\\|").replace("\n", " ")

        lines = ["| ID | Area | Test | Steps | Expected result | Actual result | Status |",
                 "|---|---|---|---|---|---|---|"]
        for r in self.results:
            lines.append(
                f"| {r.case_id} | {cell(r.area)} | {cell(r.title)} | {cell(r.steps)} | {cell(r.expected)} "
                f"| {cell(r.actual)} | **{r.status}** |"
            )
        return "\n".join(lines)

    def summary(self):
        return (f"{len(self.results)} test cases: {self.passed} passed, {self.failed} failed "
                f"(run {datetime.now():%Y-%m-%d %H:%M})")
