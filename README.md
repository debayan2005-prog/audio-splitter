# Stem Splitter

Stem Splitter is a Windows desktop app that separates a song into vocals, drums, bass, and other instruments. Lower selected parts and save a new WAV mix.

## What you need

- Windows 10 or Windows 11 (64-bit)
- Python 3.13 (64-bit)
- Internet access to install packages and download the separation model
- Free disk space for the model and output files

This is a desktop app. Android is not currently supported.

## Install on Windows

### Download from GitHub

1. Open https://github.com/debayan2005-prog/audio-splitter
2. Click **Code**, then **Download ZIP**.
3. When it downloads, right-click the ZIP and choose **Extract All**.
4. Open the extracted project folder.
5. Click the folder address bar, type powershell, and press Enter. PowerShell opens in that folder.

### Or clone with Git

Open PowerShell in the folder where you want the project and run:

```powershell
git clone https://github.com/debayan2005-prog/audio-splitter.git
cd audio-splitter
```

### Install the required packages

In PowerShell, from inside the project folder, run each command:

```powershell
py -3.13 -m venv .venv
./.venv/Scripts/python.exe -m pip install --upgrade pip
./.venv/Scripts/python.exe -m pip install -r requirements.txt
```

Wait until installation completes. You do not need to activate the virtual environment. If py -3.13 is not recognized, install 64-bit Python 3.13 from https://www.python.org/downloads/ and try again.

## Start the app

After setup, choose either way:

- Double-click **Start Stem Splitter.vbs** to open the app without a separate command prompt.
- Or run this in PowerShell from the project folder:

```powershell
./.venv/Scripts/python.exe app.py
```

The VBS file is a launcher, not a standalone installer. Keep it in the project folder with the .venv folder.

## Use the app

1. Click **Browse for audio** and choose an audio file. Supported formats include WAV, MP3, FLAC, OGG, and M4A.
2. Optionally click **Play** to preview the song; click **Stop** to stop playback.
3. Click **Separate audio**. The app creates vocals, drums, bass, and other stems. The first run downloads the Demucs model and may take longer. Separation time depends on song length and computer speed. Leave the app open while it runs.
4. After separation, select the stems you want to reduce.
5. Adjust the volume slider for each selected stem. **0 dB** keeps its original level; lower levels reduce it.
6. Optionally enable kick reduction. This approximate filter reduces some low-frequency kick-like sound; it is not a separate AI kick stem.
7. Click **Create remix** (or the remix button shown in the app) to combine the adjusted stems and save a WAV mix.
8. Use the app's output-folder button, if shown, to find the stems and remix.

## Find your output files

Separated WAV files are saved in a folder similar to:

```text
separated/htdemucs/<song name>/
```

It contains vocals.wav, drums.wav, bass.wav, and other.wav. The remix is saved as remix.wav in the output location shown by the app.

## What separation can and cannot do

- Demucs estimates four broad sources: vocals, drums, bass, and other.
- Electric guitar is usually included in **other**, along with piano, synthesizers, and other instruments. There is no dedicated electric-guitar stem, so reducing **other** may also reduce those sounds.
- Reducing **drums** lowers the whole drum stem. Kick reduction can also affect bass, toms, and other low sounds.
- Separation is an estimate. Some sound may remain in another stem, and results vary by song.

## Privacy

Audio separation runs on your computer. The app does not upload your selected songs to this GitHub repository. The installed Demucs package downloads its model for local use.

## Troubleshooting

- **The app will not start:** confirm setup finished, then run `./.venv/Scripts/python.exe app.py` in PowerShell from the project folder and read any error shown.
- **PowerShell says scripts are disabled:** activation is not required; use the commands above directly.
- **Separation is slow:** CPU processing can take several minutes or longer for long songs. Wait for the progress indicator to finish.
- **A file will not open:** try WAV or MP3 and check that it plays in another audio player.
- **You cannot find the remix:** use the app's output-folder button and check the output location shown in the app.

## Update your Git checkout

If you cloned the repository with Git, open PowerShell in the project folder and run:

```powershell
git pull origin main
```

If you downloaded a ZIP, download and extract the latest ZIP again.

## License

See the repository files for license information.
