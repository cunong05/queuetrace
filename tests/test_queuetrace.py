import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from queuetrace.agent import dedupe_items, parse_date


def test_parse_date_ok():
    out = parse_date("2026-12-28", today=date(2026, 12, 21))
    assert out == {"ok": True, "date": "2026-12-28", "days_left": 7}


def test_parse_date_impossible_raises():
    try:
        parse_date("2026-13-40")
        raise AssertionError("should have raised")
    except ValueError:
        pass


def test_dedupe_removes_case_and_punctuation_dupes():
    out = dedupe_items([
        "- ship invoice @rina due 2026-12-20 BLOCKED",
        "- Ship invoice @rina due 2026-12-20 blocked!!",
        "- book flight due 2026-12-30",
        "- book flight due 2026-12-30",
    ])
    assert out["removed"] == 2
    assert len(out["kept"]) == 2


if __name__ == "__main__":
    test_parse_date_ok()
    test_parse_date_impossible_raises()
    test_dedupe_removes_case_and_punctuation_dupes()
    print("3/3 tests passed")
