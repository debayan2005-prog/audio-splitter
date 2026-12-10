import os
import subprocess
import sys
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
import numpy as np
import pygame
import soundfile as sf
from scipy.signal import butter, sosfilt


selected_audio = None
current_stem_folder = None
stem_checks = {}

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


def choose_audio():
    global selected_audio, current_stem_folder

    file_path = filedialog.askopenfilename(
        title="Choose an audio file",
        filetypes=[
            ("Audio files", "*.mp3 *.wav *.flac *.ogg *.m4a"),
            ("All files", "*.*"),
        ],
    )

    if file_path:
        selected_audio = file_path
        current_stem_folder = None
        file_name_label.configure(text=Path(file_path).name)
        file_path_label.configure(text=file_path)
        status_label.configure(text="Audio ready to preview or separate.")
        mix_button.configure(state="disabled")
        open_folder_button.configure(state="disabled")


def play_audio():
    if selected_audio is None:
        messagebox.showinfo(
            "Choose a file",
            "Browse for an audio file first.",
            parent=window,
        )
        return

    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()

        pygame.mixer.music.load(selected_audio)
        pygame.mixer.music.play()
        status_label.configure(text="Playing audio…")
    except pygame.error as error:
        messagebox.showerror(
            "Playback error",
            str(error),
            parent=window,
        )


def stop_audio():
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()

    status_label.configure(text="Playback stopped.")


def separate_stems():
    if selected_audio is None:
        messagebox.showinfo(
            "Choose a file",
            "Browse for an audio file first.",
            parent=window,
        )
        return

    audio_path = selected_audio

    browse_button.configure(state="disabled")
    separate_button.configure(state="disabled")
    mix_button.configure(state="disabled")
    status_label.configure(text="Separating audio. This can take a few minutes…")
    progress_bar.start()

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
    global current_stem_folder

    progress_bar.stop()
    progress_bar.set(0)
    browse_button.configure(state="normal")
    separate_button.configure(state="normal")

    if success:
        current_stem_folder = Path(message)
        status_label.configure(text="Separation finished. Choose parts to reduce.")
        mix_button.configure(state="normal")
        open_folder_button.configure(state="normal")
    else:
        status_label.configure(text="Separation failed.")
        messagebox.showerror(
            "Separation error",
            message,
            parent=window,
        )


def update_reduction_label(value):
    reduction_value_label.configure(text=f"{int(float(value))} dB")


def update_kick_cutoff_label(value):
    kick_cutoff_value_label.configure(text=f"{int(float(value))} Hz")


def update_kick_reduction_label(value):
    kick_reduction_value_label.configure(text=f"{int(float(value))} dB")


def create_remix():
    if current_stem_folder is None:
        messagebox.showinfo(
            "Separate audio first",
            "Click Separate audio before creating a remix.",
            parent=window,
        )
        return

    selected_stems = [
        stem_name
        for stem_name, checkbox_value in stem_checks.items()
        if checkbox_value.get()
    ]

    reduce_kick = kick_checkbox_value.get()

    if not selected_stems and not reduce_kick:
        messagebox.showinfo(
            "Choose parts",
            "Select at least one stem or enable kick reduction.",
            parent=window,
        )
        return

    reduction_db = float(reduction_slider.get())
    kick_cutoff_hz = float(kick_cutoff_slider.get())
    kick_reduction_db = float(kick_reduction_slider.get())

    browse_button.configure(state="disabled")
    separate_button.configure(state="disabled")
    mix_button.configure(state="disabled")
    status_label.configure(text="Creating your remix…")
    progress_bar.start()

    thread = threading.Thread(
        target=run_mix,
        args=(
            current_stem_folder,
            selected_stems,
            reduction_db,
            reduce_kick,
            kick_cutoff_hz,
            kick_reduction_db,
        ),
        daemon=True,
    )
    thread.start()


def run_mix(
    stem_folder,
    selected_stems,
    reduction_db,
    reduce_kick,
    kick_cutoff_hz,
    kick_reduction_db,
):
    try:
        stem_names = ["vocals", "drums", "bass", "other"]
        stem_audio = {}
        sample_rate = None
        expected_shape = None

        for stem_name in stem_names:
            stem_path = stem_folder / f"{stem_name}.wav"
            audio, rate = sf.read(
                stem_path,
                dtype="float32",
                always_2d=True,
            )

            if sample_rate is None:
                sample_rate = rate
                expected_shape = audio.shape
            elif rate != sample_rate or audio.shape != expected_shape:
                raise ValueError(
                    "The separated stem files have different audio formats."
                )

            stem_audio[stem_name] = audio

        mix = np.zeros_like(stem_audio["vocals"])
        stem_gain = 10 ** (-reduction_db / 20)
        kick_gain = 10 ** (-kick_reduction_db / 20)

        for stem_name, audio in stem_audio.items():
            if stem_name in selected_stems:
                audio = audio * stem_gain

            if stem_name == "drums" and reduce_kick:
                safe_cutoff = min(
                    kick_cutoff_hz,
                    sample_rate * 0.45,
                )
                lowpass = butter(
                    4,
                    safe_cutoff,
                    btype="lowpass",
                    fs=sample_rate,
                    output="sos",
                )
                low_frequencies = sosfilt(lowpass, audio, axis=0)
                audio = audio - low_frequencies + (low_frequencies * kick_gain)

            mix += audio

        peak = float(np.max(np.abs(mix)))
        if peak > 0.99:
            mix = mix * (0.99 / peak)

        remix_path = stem_folder / "remix.wav"
        sf.write(
            remix_path,
            mix,
            sample_rate,
            subtype="PCM_16",
        )

        window.after(
            0,
            lambda: finish_mix(True, str(remix_path)),
        )

    except Exception as error:
        error_text = str(error)
        window.after(
            0,
            lambda: finish_mix(False, error_text),
        )


def finish_mix(success, message):
    progress_bar.stop()
    progress_bar.set(0)
    browse_button.configure(state="normal")
    separate_button.configure(state="normal")
    mix_button.configure(state="normal")

    if success:
        status_label.configure(text=f"Remix saved: {message}")
    else:
        status_label.configure(text="Could not create the remix.")
        messagebox.showerror(
            "Remix error",
            message,
            parent=window,
        )


def open_stems_folder():
    if current_stem_folder and current_stem_folder.exists():
        os.startfile(str(current_stem_folder))


window = ctk.CTk()
window.title("Stem Splitter")
window.geometry("900x900")
window.minsize(760, 700)
window.configure(fg_color="#0B1220")
window.grid_columnconfigure(0, weight=1)
window.grid_rowconfigure(0, weight=1)

page = ctk.CTkScrollableFrame(
    window,
    fg_color="#0B1220",
    corner_radius=0,
)
page.grid(row=0, column=0, sticky="nsew", padx=22, pady=18)
page.grid_columnconfigure(0, weight=1)

header = ctk.CTkFrame(page, fg_color="transparent")
header.grid(row=0, column=0, sticky="ew", pady=(0, 20))
header.grid_columnconfigure(0, weight=1)

ctk.CTkLabel(
    header,
    text="STEM SPLITTER",
    font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
    text_color="#F3F6FC",
).grid(row=0, column=0, sticky="w")

ctk.CTkLabel(
    header,
    text="Separate a song, reduce selected parts, and save a new mix.",
    font=ctk.CTkFont(family="Segoe UI", size=14),
    text_color="#9BAAC0",
).grid(row=1, column=0, sticky="w", pady=(5, 0))

file_card = ctk.CTkFrame(
    page,
    corner_radius=18,
    fg_color="#141F30",
    border_width=1,
    border_color="#26364A",
)
file_card.grid(row=1, column=0, sticky="ew", pady=(0, 14))
file_card.grid_columnconfigure(0, weight=1)

ctk.CTkLabel(
    file_card,
    text="1. Choose your audio",
    font=ctk.CTkFont(family="Segoe UI", size=17, weight="bold"),
    text_color="#F3F6FC",
).grid(row=0, column=0, sticky="w", padx=20, pady=(17, 10))

browse_button = ctk.CTkButton(
    file_card,
    text="Browse for audio",
    command=choose_audio,
    height=40,
    corner_radius=10,
)
browse_button.grid(row=1, column=0, sticky="w", padx=20)

file_name_label = ctk.CTkLabel(
    file_card,
    text="No audio selected",
    font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
    text_color="#E6EDF7",
    anchor="w",
    wraplength=730,
)
file_name_label.grid(row=2, column=0, sticky="ew", padx=20, pady=(12, 2))

file_path_label = ctk.CTkLabel(
    file_card,
    text="",
    font=ctk.CTkFont(family="Segoe UI", size=11),
    text_color="#8798AF",
    anchor="w",
    wraplength=730,
)
file_path_label.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 16))

playback_card = ctk.CTkFrame(
    page,
    corner_radius=18,
    fg_color="#141F30",
    border_width=1,
    border_color="#26364A",
)
playback_card.grid(row=2, column=0, sticky="ew", pady=(0, 14))
playback_card.grid_columnconfigure((0, 1), weight=1)

ctk.CTkLabel(
    playback_card,
    text="2. Preview",
    font=ctk.CTkFont(family="Segoe UI", size=17, weight="bold"),
    text_color="#F3F6FC",
).grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(16, 10))

ctk.CTkButton(
    playback_card,
    text="▶   Play",
    command=play_audio,
    height=38,
    corner_radius=10,
    fg_color="#23334A",
    hover_color="#304660",
).grid(row=1, column=0, sticky="ew", padx=(20, 7), pady=(0, 16))

ctk.CTkButton(
    playback_card,
    text="■   Stop",
    command=stop_audio,
    height=38,
    corner_radius=10,
    fg_color="#23334A",
    hover_color="#304660",
).grid(row=1, column=1, sticky="ew", padx=(7, 20), pady=(0, 16))

separation_card = ctk.CTkFrame(
    page,
    corner_radius=18,
    fg_color="#141F30",
    border_width=1,
    border_color="#26364A",
)
separation_card.grid(row=3, column=0, sticky="ew", pady=(0, 14))
separation_card.grid_columnconfigure(0, weight=1)

ctk.CTkLabel(
    separation_card,
    text="3. Separate into stems",
    font=ctk.CTkFont(family="Segoe UI", size=17, weight="bold"),
    text_color="#F3F6FC",
).grid(row=0, column=0, sticky="w", padx=20, pady=(16, 4))

ctk.CTkLabel(
    separation_card,
    text="Creates vocals, drums, bass, and other WAV files.",
    font=ctk.CTkFont(family="Segoe UI", size=12),
    text_color="#9BAAC0",
).grid(row=1, column=0, sticky="w", padx=20, pady=(0, 12))

separate_button = ctk.CTkButton(
    separation_card,
    text="Separate audio",
    command=separate_stems,
    height=42,
    corner_radius=10,
)
separate_button.grid(row=2, column=0, sticky="ew", padx=20)

progress_bar = ctk.CTkProgressBar(
    separation_card,
    mode="indeterminate",
    height=8,
    progress_color="#4D9FFF",
)
progress_bar.grid(row=3, column=0, sticky="ew", padx=20, pady=(12, 8))
progress_bar.set(0)

status_label = ctk.CTkLabel(
    separation_card,
    text="Ready.",
    font=ctk.CTkFont(family="Segoe UI", size=12),
    text_color="#9BAAC0",
    anchor="w",
    wraplength=730,
)
status_label.grid(row=4, column=0, sticky="ew", padx=20, pady=(0, 10))

open_folder_button = ctk.CTkButton(
    separation_card,
    text="Open stems folder",
    command=open_stems_folder,
    height=36,
    corner_radius=10,
    fg_color="#23334A",
    hover_color="#304660",
    state="disabled",
)
open_folder_button.grid(row=5, column=0, sticky="ew", padx=20, pady=(0, 16))

mix_card = ctk.CTkFrame(
    page,
    corner_radius=18,
    fg_color="#141F30",
    border_width=1,
    border_color="#26364A",
)
mix_card.grid(row=4, column=0, sticky="ew", pady=(0, 14))
mix_card.grid_columnconfigure(0, weight=1)

ctk.CTkLabel(
    mix_card,
    text="4. Reduce stems and create a remix",
    font=ctk.CTkFont(family="Segoe UI", size=17, weight="bold"),
    text_color="#F3F6FC",
).grid(row=0, column=0, sticky="w", padx=20, pady=(16, 5))

ctk.CTkLabel(
    mix_card,
    text="Choose stems to lower. Guitar is often in Other.",
    font=ctk.CTkFont(family="Segoe UI", size=12),
    text_color="#9BAAC0",
).grid(row=1, column=0, sticky="w", padx=20, pady=(0, 10))

stem_grid = ctk.CTkFrame(mix_card, fg_color="transparent")
stem_grid.grid(row=2, column=0, sticky="ew", padx=20)
stem_grid.grid_columnconfigure((0, 1), weight=1)

stem_labels = [
    ("vocals", "Vocals"),
    ("drums", "Drums"),
    ("bass", "Bass"),
    ("other", "Other (often includes guitar)"),
]

for index, (stem_name, label_text) in enumerate(stem_labels):
    checkbox_value = ctk.BooleanVar(value=False)
    stem_checks[stem_name] = checkbox_value

    ctk.CTkCheckBox(
        stem_grid,
        text=label_text,
        variable=checkbox_value,
        font=ctk.CTkFont(family="Segoe UI", size=13),
        text_color="#E6EDF7",
        checkbox_width=20,
        checkbox_height=20,
    ).grid(
        row=index // 2,
        column=index % 2,
        sticky="w",
        padx=4,
        pady=8,
    )

ctk.CTkLabel(
    mix_card,
    text="Stem volume reduction",
    font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
    text_color="#E6EDF7",
).grid(row=3, column=0, sticky="w", padx=20, pady=(12, 4))

reduction_row = ctk.CTkFrame(mix_card, fg_color="transparent")
reduction_row.grid(row=4, column=0, sticky="ew", padx=20)
reduction_row.grid_columnconfigure(0, weight=1)

reduction_slider = ctk.CTkSlider(
    reduction_row,
    from_=0,
    to=60,
    number_of_steps=60,
    command=update_reduction_label,
)
reduction_slider.set(24)
reduction_slider.grid(row=0, column=0, sticky="ew", padx=(0, 14))

reduction_value_label = ctk.CTkLabel(
    reduction_row,
    text="24 dB",
    width=60,
    text_color="#73B7FF",
)
reduction_value_label.grid(row=0, column=1)

ctk.CTkLabel(
    mix_card,
    text="0 dB keeps a selected stem unchanged; 60 dB makes it almost silent.",
    font=ctk.CTkFont(family="Segoe UI", size=11),
    text_color="#8798AF",
).grid(row=5, column=0, sticky="w", padx=20, pady=(2, 12))

kick_checkbox_value = ctk.BooleanVar(value=False)

ctk.CTkCheckBox(
    mix_card,
    text="Also reduce kick-like low frequencies in the drum stem",
    variable=kick_checkbox_value,
    font=ctk.CTkFont(family="Segoe UI", size=13),
    text_color="#E6EDF7",
    checkbox_width=20,
    checkbox_height=20,
).grid(row=6, column=0, sticky="w", padx=20, pady=(4, 8))

ctk.CTkLabel(
    mix_card,
    text="Kick cutoff frequency",
    font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
    text_color="#E6EDF7",
).grid(row=7, column=0, sticky="w", padx=20, pady=(4, 2))

kick_cutoff_row = ctk.CTkFrame(mix_card, fg_color="transparent")
kick_cutoff_row.grid(row=8, column=0, sticky="ew", padx=20)
kick_cutoff_row.grid_columnconfigure(0, weight=1)

kick_cutoff_slider = ctk.CTkSlider(
    kick_cutoff_row,
    from_=40,
    to=180,
    number_of_steps=28,
    command=update_kick_cutoff_label,
)
kick_cutoff_slider.set(100)
kick_cutoff_slider.grid(row=0, column=0, sticky="ew", padx=(0, 14))

kick_cutoff_value_label = ctk.CTkLabel(
    kick_cutoff_row,
    text="100 Hz",
    width=70,
    text_color="#73B7FF",
)
kick_cutoff_value_label.grid(row=0, column=1)

ctk.CTkLabel(
    mix_card,
    text="Kick reduction",
    font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
    text_color="#E6EDF7",
).grid(row=9, column=0, sticky="w", padx=20, pady=(10, 2))

kick_reduction_row = ctk.CTkFrame(mix_card, fg_color="transparent")
kick_reduction_row.grid(row=10, column=0, sticky="ew", padx=20)
kick_reduction_row.grid_columnconfigure(0, weight=1)

kick_reduction_slider = ctk.CTkSlider(
    kick_reduction_row,
    from_=0,
    to=36,
    number_of_steps=36,
    command=update_kick_reduction_label,
)
kick_reduction_slider.set(18)
kick_reduction_slider.grid(row=0, column=0, sticky="ew", padx=(0, 14))

kick_reduction_value_label = ctk.CTkLabel(
    kick_reduction_row,
    text="18 dB",
    width=70,
    text_color="#73B7FF",
)
kick_reduction_value_label.grid(row=0, column=1)

ctk.CTkLabel(
    mix_card,
    text="Kick-only control is approximate and may affect other low drum sounds.",
    font=ctk.CTkFont(family="Segoe UI", size=11),
    text_color="#8798AF",
    wraplength=730,
).grid(row=11, column=0, sticky="w", padx=20, pady=(6, 14))

mix_button = ctk.CTkButton(
    mix_card,
    text="Create remix WAV",
    command=create_remix,
    height=44,
    corner_radius=10,
    font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
    state="disabled",
)
mix_button.grid(row=12, column=0, sticky="ew", padx=20, pady=(0, 18))

ctk.CTkLabel(
    page,
    text="Audio is processed locally on this computer.",
    font=ctk.CTkFont(family="Segoe UI", size=11),
    text_color="#71839A",
).grid(row=5, column=0, pady=(0, 12))

window.mainloop()