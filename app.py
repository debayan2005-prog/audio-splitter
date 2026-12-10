import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import subprocess
import sys
import threading

import pygame


selected_audio = None


def choose_audio():
    global selected_audio

    file_path = filedialog.askopenfilename(
        title="Choose an audio file",
        filetypes=[
            ("Audio files", "*.mp3 *.wav *.flac *.ogg *.m4a"),
            ("All files", "*.*"),
        ],
    )

    if file_path:
        selected_audio = file_path
        selected_file.config(text=file_path)
        status_label.config(text="Audio file selected.")


def play_audio():
    if selected_audio is None:
        messagebox.showinfo("Choose a file", "Browse for an audio file first.")
        return

    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()

        pygame.mixer.music.load(selected_audio)
        pygame.mixer.music.play()
    except pygame.error as error:
        messagebox.showerror("Playback error", str(error))


def stop_audio():
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()


def separate_stems():
    if selected_audio is None:
        messagebox.showinfo("Choose a file", "Browse for an audio file first.")
        return

    audio_path = selected_audio

    separate_button.config(state=tk.DISABLED)
    status_label.config(text="Separating audio… please wait.")

    thread = threading.Thread(
        target=run_separation,
        args=(audio_path,),
        daemon=True,
    )
    thread.start()


def run_separation(audio_path):
    output_folder = Path(__file__).parent / "separated"

    command = [
        sys.executable,
        "-m",
        "demucs.separate",
        "-n",
        "htdemucs",
        "-d",
        "cpu",
        "-o",
        str(output_folder),
        audio_path,
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            error_text = result.stderr[-2000:] or result.stdout[-2000:]
            window.after(
                0,
                lambda: finish_separation(False, error_text),
            )
            return

        stem_folder = output_folder / "htdemucs" / Path(audio_path).stem
        window.after(
            0,
            lambda: finish_separation(True, str(stem_folder)),
        )

    except Exception as error:
        error_text = str(error)
        window.after(
            0,
            lambda: finish_separation(False, error_text),
        )


def finish_separation(success, message):
    separate_button.config(state=tk.NORMAL)

    if success:
        status_label.config(text=f"Separation finished. Stems saved in:\n{message}")
        messagebox.showinfo(
            "Finished",
            f"The four stems have been saved here:\n\n{message}",
        )
    else:
        status_label.config(text="Separation failed.")
        messagebox.showerror("Separation error", message)


window = tk.Tk()
window.title("My Audio Splitter")
window.geometry("720x360")

heading = tk.Label(
    window,
    text="Choose an audio file to work with",
    font=("Arial", 12),
)
heading.pack(pady=(20, 12))

browse_button = tk.Button(
    window,
    text="Browse for audio",
    command=choose_audio,
)
browse_button.pack()

selected_file = tk.Label(
    window,
    text="No file selected",
    wraplength=660,
)
selected_file.pack(pady=12)

play_button = tk.Button(
    window,
    text="Play",
    command=play_audio,
)
play_button.pack(pady=3)

stop_button = tk.Button(
    window,
    text="Stop",
    command=stop_audio,
)
stop_button.pack(pady=3)

separate_button = tk.Button(
    window,
    text="Separate into stems",
    command=separate_stems,
)
separate_button.pack(pady=10)

status_label = tk.Label(
    window,
    text="Ready.",
    wraplength=660,
)
status_label.pack(pady=8)

window.mainloop()