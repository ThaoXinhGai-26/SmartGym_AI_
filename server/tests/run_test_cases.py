"""Run documented cases and write their observed outcomes to a CSV report."""

from __future__ import annotations

import csv
import argparse
import sys
import traceback
import unittest
from datetime import datetime
from pathlib import Path

from tests.case_support import CASE_FILE, load_cases

RESULT_FILE = Path(__file__).with_name("results") / "TestCase_SmartGym_AI_results.csv"


class CsvResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes = {}

    def _save(self, test, status, detail=""):
        case = getattr(test, "case", None)
        if case:
            self.outcomes[case["Mã test case"]] = (status, detail)

    def addSuccess(self, test):
        super().addSuccess(test)
        self._save(test, "Pass")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._save(test, "Fail", " ".join(traceback.format_exception_only(err[0], err[1])).strip())

    def addError(self, test, err):
        super().addError(test, err)
        self._save(test, "Fail", " ".join(traceback.format_exception_only(err[0], err[1])).strip())

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._save(test, "Untested", reason)


class CsvRunner(unittest.TextTestRunner):
    resultclass = CsvResult


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uc", help="Run one UC page suite and update only its rows in the CSV")
    options = parser.parse_args()
    suite_name = f"tests.test_documented_cases.Test{options.uc}PageCases" if options.uc else "tests.test_documented_cases"
    suite = unittest.defaultTestLoader.loadTestsFromName(suite_name)
    result = CsvRunner(verbosity=2).run(suite)
    rows = load_cases()
    previous = {}
    if options.uc and RESULT_FILE.exists():
        with RESULT_FILE.open(encoding="utf-8-sig", newline="") as stream:
            previous = {row["Mã test case"]: row for row in csv.DictReader(stream)}
    tested_at = datetime.now().astimezone().isoformat(timespec="seconds")
    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with RESULT_FILE.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            prior = previous.get(row["Mã test case"], {})
            if row["Mã test case"] in result.outcomes:
                status, detail = result.outcomes[row["Mã test case"]]
                row["Ngày kiểm thử"] = tested_at
                row["Người kiểm thử"] = "Automated test runner"
                row["Ghi chú"] = detail.replace("\r", " ").replace("\n", " | ")[:2000] if detail else ""
            elif prior:
                status = prior.get("Kết quả", "Untested")
                row["Ngày kiểm thử"] = prior.get("Ngày kiểm thử", "")
                row["Người kiểm thử"] = prior.get("Người kiểm thử", "")
                row["Ghi chú"] = prior.get("Ghi chú", "")
            else:
                status, detail = "Untested", "Không có kết quả chạy cho ca này."
                row["Ngày kiểm thử"] = tested_at
                row["Người kiểm thử"] = "Automated test runner"
                row["Ghi chú"] = detail
            row["Kết quả"] = status
            writer.writerow(row)

    counts = {name: sum(1 for status, _ in result.outcomes.values() if status == name)
              for name in ("Pass", "Fail", "Untested")}
    print(f"\nCSV kết quả thực chạy: {RESULT_FILE}")
    print(f"Pass: {counts['Pass']} | Fail: {counts['Fail']} | Untested: {counts['Untested']}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
