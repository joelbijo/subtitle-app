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


def make_subtitles(video_path, srt_path, model_name="small"):
    """Translate the video's speech to English and save it as srt_path.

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

    start = time.perf_counter()
    segments = []
    try:
        # Nothing is translated yet here; the work happens in the loop below.
        pieces, info = model.transcribe(video_path, task="translate", vad_filter=True)
        print(f"Detected language: {info.language} "
              f"({info.language_probability:.0%} sure)")
        for piece in pieces:
            done = piece.end / info.duration if info.duration else 0
            print(f"{done:4.0%}  [{format_timestamp(piece.start)}] {piece.text.strip()}")
            segments.append((piece.start, piece.end, piece.text))
    except Exception as e:
        raise ValueError(f"Could not translate {video_path}: {e}")
    translate_seconds = time.perf_counter() - start

    # Write to .tmp first, then rename, so a crash never leaves a half .srt.
    tmp_path = srt_path + ".tmp"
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
