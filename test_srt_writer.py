"""Checks for srt_writer.py. Run with:  python test_srt_writer.py"""

from srt_writer import format_timestamp, segments_to_srt

# --- format_timestamp ---
assert format_timestamp(0) == "00:00:00,000"
assert format_timestamp(62.5) == "00:01:02,500"
assert format_timestamp(3725.042) == "01:02:05,042"      # over an hour
assert format_timestamp(59.9996) == "00:01:00,000"       # rounds up cleanly
assert format_timestamp(36000) == "10:00:00,000"         # 10 hours

# --- segments_to_srt ---
fake_segments = [
    (62.5, 65.0, "Where are you going?"),
    (65.8, 67.2, "  Home.  "),   # extra spaces should be removed
]
expected = (
    "1\n"
    "00:01:02,500 --> 00:01:05,000\n"
    "Where are you going?\n"
    "\n"
    "2\n"
    "00:01:05,800 --> 00:01:07,200\n"
    "Home.\n"
)
result = segments_to_srt(fake_segments)
assert result == expected, f"Got:\n{result!r}"

assert segments_to_srt([]) == ""   # no speech -> empty text, no crash

print(result)
print("All tests passed")
