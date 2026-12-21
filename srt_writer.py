"""Turn speech segments (start, end, text) into .srt subtitle text."""


def format_timestamp(seconds):
    """Turn a number of seconds (like 62.5) into SRT time: 00:01:02,500."""
    # Convert to whole milliseconds FIRST, so 59.9996 becomes 60000
    # (not a broken "59,1000").
    total_ms = round(seconds * 1000)

    hours = total_ms // 3_600_000          # 1 hour = 3,600,000 ms
    minutes = total_ms % 3_600_000 // 60_000
    secs = total_ms % 60_000 // 1000
    ms = total_ms % 1000

    # :02 means "at least 2 digits, pad with zeros" (5 -> 05)
    return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"


def segments_to_srt(segments):
    """Build the full .srt text from a list of (start, end, text) segments."""
    blocks = []
    # enumerate(..., start=1) numbers the segments 1, 2, 3, ...
    for number, (start, end, text) in enumerate(segments, start=1):
        block = (
            f"{number}\n"
            f"{format_timestamp(start)} --> {format_timestamp(end)}\n"
            f"{text.strip()}\n"
        )
        blocks.append(block)
    # An empty line between blocks separates the subtitles
    return "\n".join(blocks)
