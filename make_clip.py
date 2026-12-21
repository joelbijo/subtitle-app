"""Copy a 5-minute piece of a movie into clips\\ for testing.

Usage:  python make_clip.py "D:\\Movies\\Some Movie.mkv" --start 20
Only READS the movie. Writes a new file; never overwrites anything.
"""

import argparse
import os
import sys

import av

CLIP_SECONDS = 5 * 60

parser = argparse.ArgumentParser(description="Make a 5-minute test clip.")
parser.add_argument("movie", help="path to the movie file")
parser.add_argument("--start", type=float, default=20,
                    help="minute to start from (default: 20)")
args = parser.parse_args()

if not os.path.isfile(args.movie):
    sys.exit(f"File not found: {args.movie}")

# Always save as .mkv: it can hold almost any kind of video/audio data.
name = os.path.splitext(os.path.basename(args.movie))[0]
os.makedirs("clips", exist_ok=True)
clip_path = os.path.join("clips", f"{name}_clip.mkv")
if os.path.exists(clip_path):
    sys.exit(f"Clip already exists, not overwriting: {clip_path}")

try:
    movie = av.open(args.movie)  # opened for reading only
except av.error.FFmpegError as e:
    sys.exit(f"Could not open as a video: {e}")

if not movie.streams.audio:
    sys.exit("This file has no audio track.")

# Keep the first video track (if any) and the first audio track.
keep = movie.streams.audio[:1] + movie.streams.video[:1]
lead = movie.streams.video[0] if movie.streams.video else movie.streams.audio[0]

clip = av.open(clip_path, "w")
out_streams = {s.index: clip.add_stream_from_template(s) for s in keep}

# Jump to the start; this lands on the nearest keyframe BEFORE it.
movie.seek(int(args.start * 60 * 1_000_000))  # seek() counts in microseconds

offset = None   # time (seconds) where the clip begins
packets = 0
finished = set()  # tracks that have reached the 5-minute mark
for packet in movie.demux(keep):
    if packet.dts is None:          # empty "end of stream" packet
        continue
    t = float(packet.dts * packet.time_base)

    if offset is None:
        # The clip begins at the first keyframe of the main track.
        if packet.stream is not lead or not packet.is_keyframe:
            continue
        offset = t
    if t < offset:                  # audio from before the keyframe
        continue
    if t >= offset + CLIP_SECONDS:
        finished.add(packet.stream.index)
        if len(finished) == len(keep):
            break                   # every track has its 5 minutes
        continue

    # Shift times so the clip starts at 0:00.
    shift = round(offset / packet.time_base)
    packet.dts -= shift
    if packet.pts is not None:
        packet.pts -= shift
    packet.stream = out_streams[packet.stream.index]
    clip.mux(packet)
    packets += 1

clip.close()
movie.close()

if packets == 0:
    os.remove(clip_path)  # only our own empty new file
    sys.exit("Nothing copied. Is --start past the end of the movie?")
print(f"Saved {clip_path} (starts at {offset / 60:.1f} min)")
