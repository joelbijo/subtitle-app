# Subtitle Translator — Project Plan

## Goal
A desktop app that creates English .srt subtitle files for movies/episodes
that don't have English subtitles. It saves the .srt next to the movie.
Two ways to use it:
- Manual: I pick a file and press Start.
- Automatic: it watches my Telegram download folder and handles new movies
  by itself.
Runs 100% offline and free. Never modifies or deletes movie files.

## My computer
- OS: Windows
- Laptop with integrated graphics only (no NVIDIA GPU) → must run on CPU.
- Telegram Desktop saves downloads to: Downloads\Telegram

## Tech choices (explain each to me before using it)
- Python 3.11+ in a virtual environment (venv)
- faster-whisper for speech → English translation (task="translate"),
  running on CPU with compute_type="int8", VAD filter turned on
- ffmpeg/ffprobe (or PyAV if it removes the need to install ffmpeg) for
  reading audio and subtitle tracks — explain which you choose and why
- Tkinter for the window (built into Python)
- watchdog library for the folder watcher (Version 2)
- Git for version history
- Don't use the "turbo" Whisper model: it is not trained for translation

## Features — Version 1 (manual mode)
1. Pick a single video file (mkv, mp4, avi, etc.)
2. Show duration and list the audio tracks; let me choose if more than one
3. If the file already has English subtitles (see "Skip rules"), warn me
   and ask whether to continue
4. Source language: auto-detect by default, option to pick manually
5. Quality setting: Fast (small model) / Accurate (medium model)
6. Start button → progress bar, estimated time remaining, Cancel button
7. Save as `<movie name>.srt` in the same folder as the movie
8. If the .srt already exists, ask before overwriting
9. When done: [Open folder] and [Play in VLC] buttons

## Features — Version 2 (automatic mode, only after V1 fully works)
10. Batch mode: pick a folder, queue all video files, process one by one
11. Folder watcher on a "Watch folder" setting
    (default: Downloads\Telegram). It must never be the app's own
    code folder. Top level only: ignore subfolders.
12. Catch-up on startup: when the app opens, scan the watch folder
    (top level only) and queue any video that still needs subtitles
    (files downloaded while the app was closed)
13. Wait until a file's size has been stable for ~30 seconds before
    processing (the download may still be in progress)
14. Automatic mode never shows pop-ups: it uses the default settings and
    the skip rules, and never overwrites an existing .srt
15. Windows notification when a file finishes or fails
16. Log file (subtitle-app.log) recording every decision with a reason,
    e.g. "Skipped Movie.mkv — embedded English subtitles found"
17. Summary at the end of a batch: succeeded / skipped / failed, and why

## Skip rules (checked in this order, before translating)
Skip the file if ANY of these is true:
1. A matching subtitle file already exists (Movie.srt or Movie.en.srt)
2. ffprobe finds an embedded subtitle stream tagged eng/en, OR one whose
   title contains "English"
3. Whisper language detection says the audio is already English
   (take a few short samples from the MIDDLE of the movie, not the start,
   because intros often have music or English logos)
Untagged subtitle tracks ("und"): a setting with three options
[translate anyway / skip / flag in log]. Default: translate anyway.
Burned-in (hardcoded) subtitles: not detected — out of scope.

## Out of scope (do NOT build)
- Burned-in subtitles or re-encoding video
- Any internet APIs or paid services
- Real-time translation while watching
- Changing, moving or deleting movie files

## Edge cases to handle
- Write to `<name>.srt.tmp` first, rename to `.srt` only when complete
  (so a crash never leaves a half-finished .srt that looks finished)
- On startup, delete leftover .srt.tmp files and re-queue those movies
- File has no audio track → clear error message / log entry, no crash
- File names with spaces / non-English characters
- Non-video files in the watch folder (photos, PDFs) → ignore silently
- Whisper hallucinations (repeated lines during music/silence): VAD on, and
  remove consecutive duplicate lines
- Long subtitle lines: max ~42 characters per line, max 2 lines per subtitle
- Work runs in a background thread so the window never freezes
- Cancel must stop cleanly and delete the .tmp file
- In batch/automatic mode, one failed file must not stop the queue
- First run downloads the Whisper model (internet needed once) — show a
  message so it doesn't look frozen
- The same file must never be queued twice

## Note: Downloads sorter (separate project)
My future Downloads sorter must IGNORE Downloads\Telegram, or the two
tools will fight over the same files.

## Build phases (one at a time, test before moving on)
- Phase 0: Setup — install Python, create venv, git init, check ffmpeg.
  Explain what a venv is and why we use it.
- Phase 1: SRT writer — a function turning (start, end, text) segments into
  .srt text, including timestamp formatting. Test with fake data.
- Phase 2: Command-line translator — run on a 5-minute test clip, output .srt.
  Show me how to make the 5-minute clip. Measure how long it takes with
  both models.
- Phase 3: Basic window — file picker, Start button, saves the .srt.
- Phase 4: Background thread, progress bar, time remaining, Cancel.
- Phase 5: Audio track selection, language choice, quality setting,
  overwrite check, Open folder / Play in VLC buttons.
- Phase 6: Skip rules (external .srt, embedded English track, English
  audio) + the warning in manual mode.
  → VERSION 1 DONE. Test on a full movie.
- Phase 7: Batch mode + log file + summary.
- Phase 8: Folder watcher + catch-up on startup + size-stable check +
  Windows notifications.
- Phase 9: Make it double-clickable (shortcut/launcher) + a README written
  for a non-programmer: how to start it, how to fix common problems.
  Pin all library versions.

## Testing checklist for each phase
- Does it work on the 5-minute clip?
- Does it handle a file name with spaces / non-English characters?
- What happens if I cancel halfway / pick a non-video file?
- (Phase 6+) A movie WITH embedded English subs → skipped?
- (Phase 6+) A movie with English audio → skipped?
- (Phase 8) Download a file while the app is closed, then open the app →
  does catch-up find it?
- (Phase 8) Start a large download → does it wait until it's finished?
- (Phase 8) Put a video inside a subfolder of Downloads\Telegram →
  is it correctly ignored?