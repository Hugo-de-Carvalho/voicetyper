# VoiceTyper — Offline Voice Typing for Windows

A global offline voice-to-text desktop application for **Windows 10/11**. Speak into your microphone and the transcribed text appears wherever your cursor is — WhatsApp Web, browsers, text editors, forms, terminals, any text field.

Powered by [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) running **100% locally** on your machine. No audio ever leaves your computer.

---

## Features

- **100% Offline** — Complete privacy, no data sent to external servers
- **CUDA GPU Acceleration** — Near-instant transcription on NVIDIA GPUs (auto-detected)
- **CPU Fallback** — Works without a GPU (slower, `small` model recommended)
- **Visual Control Panel** — Modern dark-themed dashboard with interactive mic button, real-time VU meter, and transcription history
- **Two Recording Modes:**
  - **Toggle** (`Ctrl+Alt+Shift`): press to start, press again to stop
  - **Push-to-Talk** (`Ctrl+Alt+Space`): hold to record, release to transcribe
- **Automatic Silence Detection** — Stops recording when you stop speaking
- **System Tray Integration** — Runs minimized with a dynamic status icon
- **Guided Onboarding** — First-run setup wizard with mic test and model download
- **Visual Settings Panel** — Language, model, hotkeys, silence sensitivity, Windows startup
- **Console Support** — Detects CMD/PowerShell and types character-by-character automatically

---

## Requirements

- Windows 10 or 11
- Python 3.11+ (tested with Python 3.14)
- Microphone
- **(Recommended)** NVIDIA GPU with CUDA for `medium` and `large-v3` models

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/Hugo-de-Carvalho/voicetyper.git
cd voicetyper

# 2. Create a virtual environment
python -m venv venv

# 3. Activate it
venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run
pythonw main.py
```

On first launch, the setup wizard will:
1. Test your microphone
2. Download the Whisper model (`small`, ~460MB, one-time only)
3. Show you the keyboard shortcuts

---

## Available Whisper Models

| Model     | Size    | Speed        | Accuracy | Recommendation          |
|-----------|---------|--------------|----------|-------------------------|
| tiny      | ~75MB   | Very fast    | Low      | Quick tests             |
| base      | ~140MB  | Fast         | Fair     | Casual CPU use          |
| small     | ~460MB  | Balanced     | Good     | **Recommended (CPU)**   |
| medium    | ~1.5GB  | Moderate     | High     | **Recommended (GPU)**   |
| large-v3  | ~3GB    | Slow         | Highest  | Dedicated CUDA GPU      |

You can switch models anytime in **Settings**.

---

## Project Structure

```
voicetyper/
├── main.py                    # Entry point and orchestrator
├── requirements.txt           # Python dependencies
├── build_exe.py               # PyInstaller build script
├── modules/
│   ├── audio_capture.py       # Audio capture via sounddevice
│   ├── whisper_engine.py      # Whisper engine (download, load, transcribe)
│   ├── text_injector.py       # Text injection into active field via clipboard
│   ├── hotkey_manager.py      # Global keyboard shortcuts
│   ├── control_panel.py       # Visual dashboard (Tkinter)
│   ├── settings_panel.py      # Settings panel
│   ├── onboarding.py          # First-run setup wizard
│   ├── tray_icon.py           # System tray icon (pystray)
│   └── notification.py        # Native Windows toast notifications
└── README.md
```

## Configuration

Settings are stored in `~/.voicetyper/config.json`:

- **Language**: `pt` (Portuguese) or `en` (English)
- **Whisper Model**: tiny, base, small, medium, large-v3
- **Keyboard Shortcuts**: fully customizable
- **Silence Threshold**: pause detection sensitivity (RMS)
- **Silence Duration**: how long to wait before auto-stop
- **Start with Windows**: automatic startup registration

Whisper models are cached in `~/.voicetyper/models/` and logs are written to `~/.voicetyper/logs/`.

---

## Technical Notes

- Compatible with **Python 3.14** (thread-safe Tkinter via queue polling pattern)
- Smart CUDA detection: automatically uses GPU when available, falls back to CPU/int8
- Global exception handling with persistent logging and native toast notifications
- Modular architecture with single-responsibility design per module

## License

MIT License
