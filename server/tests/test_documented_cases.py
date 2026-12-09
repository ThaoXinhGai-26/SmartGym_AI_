"""Executable tests generated one case at a time from the supplied test plan."""

from tests.case_support import load_cases, make_page_test_class

PAGE_CODES = sorted({row["Mã chức năng"] for row in load_cases()})
for _code in PAGE_CODES:
    globals()[f"Test{_code}PageCases"] = make_page_test_class(_code)
