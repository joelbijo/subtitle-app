"""The Subtitle Translator window.  Run with:  python app.py"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox

from translate import make_subtitles

VIDEO_TYPES = [
    ("Video files", "*.mkv *.mp4 *.avi *.mov *.webm *.m4v *.wmv"),
    ("All files", "*.*"),
]


def choose_video():
    """Open the Windows file picker and remember the chosen video."""
    path = filedialog.askopenfilename(title="Choose a video", filetypes=VIDEO_TYPES)
    if path:  # empty if you pressed Cancel in the picker
        video_path.set(os.path.normpath(path))  # show C:\... not C:/...
        status.config(text="Ready. Press Start.")


def start():
    """Translate the chosen video and save <movie name>.srt next to it."""
    video = video_path.get()
    if not video:
        messagebox.showwarning("No video", "Choose a video first.")
        return

    srt = os.path.splitext(video)[0] + ".srt"
    status.config(text="Translating... the window will freeze until it's done.")
    window.update()  # draw the new text now, before the freeze starts

    try:
        count = make_subtitles(video, srt)  # uses the small (Fast) model
    except Exception as e:  # bad file, no internet for the first download, etc.
        status.config(text="Failed.")
        messagebox.showerror("Could not make subtitles", str(e))
        return

    status.config(text="Done.")
    messagebox.showinfo("Done", f"Saved {count} subtitles to:\n{srt}")


# --- Build the window ---
window = tk.Tk()
window.title("Subtitle Translator")
window.minsize(420, 0)

video_path = tk.StringVar()  # a text value the label below shows automatically

tk.Button(window, text="Choose video...", command=choose_video).pack(pady=(20, 5))
tk.Label(window, textvariable=video_path, wraplength=400).pack(padx=20)
tk.Button(window, text="Start", width=12, command=start).pack(pady=10)
status = tk.Label(window, text="Choose a video to begin.")
status.pack(pady=(0, 20))

window.mainloop()  # keep the window open and responding to clicks
