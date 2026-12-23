"""Translate a video's speech to English and save an .srt next to it.

Usage:  python translate.py "clips\\Some Movie_clip.mkv" --model small
Other files (like app.py) can use make_subtitles() directly.
"""

import argparse
import os
import sys
import time

import av
from faster_whisper import WhisperModel

from srt_writer import format_timestamp, segments_to_srt


class Cancelled(Exception):
    """Raised when the user pressed Cancel."""


def make_subtitles(video_path, srt_path, model_name="small",
                   on_progress=None, stop=None):
    """Translate the video's speech to English and save it as srt_path.

    on_progress: optional function, called with a number from 0 to 1.
    stop: optional threading.Event; when it is set, stop and raise Cancelled.
    Returns the number of subtitles. Raises ValueError with a readable
    message if the file can't be used.
    """
    if not os.path.isfile(video_path):
        raise ValueError(f"File not found: {video_path}")
    if os.path.exists(srt_path):
        raise ValueError(f"Already exists, not overwriting: {srt_path}")

    # Check the file is a video with sound before loading the (slow) model.
    try:
        with av.open(video_path) as f:
            has_audio = len(f.streams.audio) > 0
    except av.error.FFmpegError:
        raise ValueError(f"Not a video file: {video_path}")
    if not has_audio:
        raise ValueError(f"This file has no audio track: {video_path}")

    print(f"Loading the {model_name} model "
          "(the first time, this downloads it - can take several minutes)...")
    start = time.perf_counter()
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    load_seconds = time.perf_counter() - start

    tmp_path = srt_path + ".tmp"
    start = time.perf_counter()
    segments = []
    try:
        if stop and stop.is_set():  # Cancel pressed while the model loaded
            raise Cancelled()
        # Nothing is translated yet here; the work happens in the loop below.
        pieces, info = model.transcribe(video_path, task="translate", vad_filter=True)
        print(f"Detected language: {info.language} "
              f"({info.language_probability:.0%} sure)")
        if on_progress:
            on_progress(0.0)  # tells the window: translating has started
        for piece in pieces:
            done = min(piece.end / info.duration, 1.0) if info.duration else 0
            print(f"{done:4.0%}  [{format_timestamp(piece.start)}] {piece.text.strip()}")
            segments.append((piece.start, piece.end, piece.text))
            if on_progress:
                on_progress(done)
            if stop and stop.is_set():
                raise Cancelled()
    except Cancelled:
        if os.path.exists(tmp_path):  # only our own temporary file
            os.remove(tmp_path)
        print("Cancelled.")
        raise  # pass the Cancelled on to whoever called us
    except Exception as e:
        raise ValueError(f"Could not translate {video_path}: {e}")
    translate_seconds = time.perf_counter() - start

    # Write to .tmp first, then rename, so a crash never leaves a half .srt.
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(segments_to_srt(segments))
    os.replace(tmp_path, srt_path)

    print(f"\nSaved {srt_path} ({len(segments)} subtitles)")
    print(f"Model load: {load_seconds:.0f} s | Translation: {translate_seconds:.0f} s")
    return len(segments)


# This part runs only when you start this file directly
# (python translate.py ...), not when app.py imports it.
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Make English subtitles.")
    parser.add_argument("video", help="path to the video file")
    parser.add_argument("--model", choices=["small", "medium"], default="small",
                        help="small = Fast, medium = Accurate (default: small)")
    args = parser.parse_args()

    # Movie.mkv -> Movie.small.srt (model in the name so both can be compared)
    srt_path = os.path.splitext(args.video)[0] + f".{args.model}.srt"
    try:
        make_subtitles(args.video, srt_path, args.model)
    except ValueError as e:
        sys.exit(str(e))
