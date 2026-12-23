"""Checks for the time-left text in app.py. Run with:  python test_time_left.py"""

from app import time_left_text

assert time_left_text(120, 0.25) == "about 6 min 0 s left"
assert time_left_text(30, 0.5) == "about 0 min 30 s left"
assert time_left_text(10, 1.0) == "about 0 min 0 s left"
assert time_left_text(5, 0.01) == "estimating time left..."   # too early
assert time_left_text(0, 0.0) == "estimating time left..."    # no divide by zero

print("All tests passed")
