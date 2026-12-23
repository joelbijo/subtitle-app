"""The Subtitle Translator window.  Run with:  python app.py"""

import os
import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from translate import Cancelled, make_subtitles

VIDEO_TYPES = [
    ("Video files", "*.mkv *.mp4 *.avi *.mov *.webm *.m4v *.wmv"),
    ("All files", "*.*"),
]

mailbox = queue.Queue()      # the background worker leaves notes here
stop_sign = threading.Event()  # raised when Cancel is pressed
translate_started = 0.0      # when translating began (for time left)


def time_left_text(elapsed, fraction):
    """E.g. 120 s elapsed at 25% done -> 'about 6 min 0 s left'."""
    if fraction < 0.05:
        return "estimating time left..."  # early guesses are wild
    seconds_left = round(elapsed / fraction * (1 - fraction))
    minutes, seconds = divmod(seconds_left, 60)
    return f"about {minutes} min {seconds} s left"


def choose_video():
    """Open the Windows file picker and remember the chosen video."""
    path = filedialog.askopenfilename(title="Choose a video", filetypes=VIDEO_TYPES)
    if path:  # empty if you pressed Cancel in the picker
        video_path.set(os.path.normpath(path))  # show C:\... not C:/...
        status.config(text="Ready. Press Start.")


def set_working(working):
    """Grey out the right buttons while a job runs."""
    normal_if_idle = "disabled" if working else "normal"
    choose_button.config(state=normal_if_idle)
    start_button.config(state=normal_if_idle)
    cancel_button.config(state="normal" if working else "disabled")


def start():
    """Start translating in the background, so the window stays responsive."""
    video = video_path.get()
    if not video:
        messagebox.showwarning("No video", "Choose a video first.")
        return

    srt = os.path.splitext(video)[0] + ".srt"
    stop_sign.clear()
    set_working(True)
    bar.config(mode="indeterminate", value=0)
    bar.start(15)  # slide back and forth: we can't tell how long loading takes
    status.config(text="Loading the model (the first time, it downloads)...")

    threading.Thread(target=work, args=(video, srt), daemon=True).start()
    window.after(200, check_mailbox)


def work(video, srt):
    """Runs in the BACKGROUND worker. Never touch the window from here:
    only leave notes in the mailbox."""
    try:
        count = make_subtitles(
            video, srt,
            on_progress=lambda fraction: mailbox.put(("progress", fraction)),
            stop=stop_sign,
        )
        mailbox.put(("done", f"Saved {count} subtitles to:\n{srt}"))
    except Cancelled:
        mailbox.put(("cancelled", None))
    except Exception as e:  # bad file, no internet for the first download, etc.
        mailbox.put(("error", str(e)))


def check_mailbox():
    """Runs in the WINDOW worker about 5 times a second: read notes, update."""
    global translate_started
    while not mailbox.empty():
        kind, value = mailbox.get()
        if kind == "progress":
            if str(bar.cget("mode")) == "indeterminate":  # first note: loading is over
                bar.stop()
                bar.config(mode="determinate")
                translate_started = time.monotonic()
            bar.config(value=value * 100)
            if not stop_sign.is_set():
                elapsed = time.monotonic() - translate_started
                status.config(text=f"Translating... {value:.0%}, "
                                   f"{time_left_text(elapsed, value)}")
        else:
            finish(kind, value)
            return  # job over: stop checking
    window.after(200, check_mailbox)  # check again in 200 ms


def finish(kind, message):
    """Show the result and make the buttons usable again."""
    bar.stop()
    bar.config(mode="determinate")
    set_working(False)
    if kind == "done":
        bar.config(value=100)
        status.config(text="Done.")
        messagebox.showinfo("Done", message)
    elif kind == "cancelled":
        bar.config(value=0)
        status.config(text="Cancelled. No subtitle file was saved.")
    else:
        status.config(text="Failed.")
        messagebox.showerror("Could not make subtitles", message)


def cancel():
    stop_sign.set()
    cancel_button.config(state="disabled")
    status.config(text="Cancelling... (finishing the current chunk)")


# This part runs only when you start this file (python app.py).
if __name__ == "__main__":
    window = tk.Tk()
    window.title("Subtitle Translator")
    window.minsize(420, 0)

    video_path = tk.StringVar()  # a text value the label below shows automatically

    choose_button = tk.Button(window, text="Choose video...", command=choose_video)
    choose_button.pack(pady=(20, 5))
    tk.Label(window, textvariable=video_path, wraplength=400).pack(padx=20)

    buttons = tk.Frame(window)  # holds Start and Cancel side by side
    buttons.pack(pady=10)
    start_button = tk.Button(buttons, text="Start", width=12, command=start)
    start_button.pack(side="left", padx=5)
    cancel_button = tk.Button(buttons, text="Cancel", width=12, command=cancel,
                              state="disabled")
    cancel_button.pack(side="left", padx=5)

    bar = ttk.Progressbar(window, length=380, maximum=100)
    bar.pack(padx=20)
    status = tk.Label(window, text="Choose a video to begin.")
    status.pack(pady=(5, 20))

    window.mainloop()  # keep the window open and responding to clicks
