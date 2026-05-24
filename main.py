import os
import sys
import json
import queue
import logging
import traceback
import threading
import tkinter as tk

# Add local path to sys.path in case modules are loaded relatively
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.notification import show_toast
from modules.text_injector import inject_text
from modules.hotkey_manager import HotkeyManager
from modules.audio_capture import AudioCapture
from modules.whisper_engine import WhisperEngine
from modules.tray_icon import TrayIconManager
from modules.settings_panel import SettingsPanel
from modules.onboarding import OnboardingWizard
from modules.control_panel import ControlPanelDashboard

class ConfigManager(dict):
    """
    A custom wrapper dict that automatically loads from and persists to config.json.
    """
    def __init__(self, filepath):
        self.filepath = filepath
        super().__init__()
        self.load()

    def load(self):
        self.clear()
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.update(data)
            except Exception as e:
                print(f"Error loading config.json: {e}")
                self._load_defaults()
        else:
            self._load_defaults()

    def _load_defaults(self):
        self.update({
            "language": "pt",
            "model": "small",
            "hotkey_toggle": "ctrl+alt+v",
            "hotkey_ptt": "ctrl+alt+space",
            "start_with_windows": False,
            "silence_threshold": 500,
            "silence_duration": 3.0,
            "onboarding_completed": False,
            "history": []
        })
        self.save()

    def save(self):
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving config.json: {e}")

def setup_global_logging() -> logging.Logger:
    """Sets up standardized logging to ~/.voicetyper/logs/voicetyper.log."""
    log_dir = os.path.join(os.path.expanduser("~"), ".voicetyper", "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "voicetyper.log")
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] (%(threadName)s) %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger("VoiceTyper")

def main():
    # 1. Setup logging
    logger = setup_global_logging()
    logger.info("=========================================")
    logger.info("VoiceTyper: Starting visual dashboard application...")
    
    # 2. Config directory and manager
    config_dir = os.path.join(os.path.expanduser("~"), ".voicetyper")
    os.makedirs(config_dir, exist_ok=True)
    config_file = os.path.join(config_dir, "config.json")
    
    local_config_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "config.json"))
    if not os.path.exists(config_file) and os.path.exists(local_config_file):
        try:
            import shutil
            shutil.copy(local_config_file, config_file)
            logger.info("VoiceTyper: Copied local config.json template to profile path")
        except Exception:
            pass
            
    config = ConfigManager(config_file)
    
    # Global exception hook to log unhandled crashes and show user notifications
    def global_exception_handler(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        err_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        logger.critical(f"Uncaught critical crash:\n{err_msg}")
        show_toast(
            "VoiceTyper Crash Inesperado",
            "O VoiceTyper encontrou um erro crítico. Os detalhes foram registrados em logs.",
            is_error=True
        )
        os._exit(1)
        
    sys.excepthook = global_exception_handler

    # Initialize a central single Tkinter root
    # Since we don't want a terminal, the Tkinter loop represents our main process loop!
    root = tk.Tk()
    # Hide root window during onboarding
    root.withdraw()

    # Thread-safe UI queue: background threads put callables here,
    # the main thread polls and executes them (Python 3.14 forbids
    # root.after() from non-main threads).
    ui_queue = queue.Queue()

    def poll_ui_queue():
        try:
            while True:
                callback = ui_queue.get_nowait()
                callback()
        except queue.Empty:
            pass
        root.after(50, poll_ui_queue)

    root.after(50, poll_ui_queue)

    # 3. Core Engine Instances
    whisper_engine = WhisperEngine(config, logger=logger)
    
    def handle_silence_timeout():
        """Triggered automatically by AudioCapture in continuous mode when silence is detected."""
        logger.info("VoiceTyper: Silence timeout triggered. Stopping continuous recording...")
        ui_queue.put(sync_stop_recording_state)

    audio_capture = AudioCapture(config, on_silence_timeout=handle_silence_timeout, logger=logger)
    
    # 4. Handle First Run Onboarding
    onboarding_completed = config.get("onboarding_completed", False)
    is_minimized_arg = "--minimized" in sys.argv
    
    if not onboarding_completed and not is_minimized_arg:
        logger.info("VoiceTyper: Launching OnboardingWizard inside central root...")
        onboarding = OnboardingWizard(root, config, audio_capture, whisper_engine)
        success = onboarding.show()
        if not success:
            logger.warning("VoiceTyper: Onboarding cancelled by user. Exiting...")
            audio_capture.terminate()
            sys.exit(0)
            
    # 5. Connect modules callbacks
    def on_start_recording(mode):
        """Starts recording. Sets state in system tray and control panel dashboard."""
        logger.info(f"VoiceTyper Callback: Recording started in '{mode}' mode")
        
        # Sync states across all GUI components
        tray_icon.set_state("recording")
        control_panel.set_state("recording")
        
        def vu_callback(rms):
            ui_queue.put(lambda r=rms: control_panel.update_vu_level(r))
            
        try:
            enable_silence = (mode == "toggle")
            audio_capture.start_recording(enable_silence_detection=enable_silence, audio_level_callback=vu_callback)
        except Exception as e:
            logger.error(f"VoiceTyper Callback: Microphone failed to open: {e}")
            show_toast("Erro de Gravação", "Microfone não encontrado ou indisponível.", is_error=True)
            tray_icon.set_state("error")
            control_panel.set_state("error")
            hotkey_manager.force_reset_state()

    def on_stop_recording():
        """Stops recording. Triggers async transcription."""
        logger.info("VoiceTyper Callback: Recording stopped. Launching transcription...")
        
        tray_icon.set_state("processing")
        control_panel.set_state("processing")
        
        wav_path = audio_capture.stop_recording()
        if not wav_path:
            logger.warning("VoiceTyper Callback: No audio captured.")
            tray_icon.set_state("idle")
            control_panel.set_state("idle")
            return
            
        whisper_engine.transcribe_async(
            audio_filepath=wav_path,
            on_success_callback=on_transcription_success,
            on_error_callback=on_transcription_error
        )

    def on_transcription_success(text):
        """Injects text into active fields and returns to idle."""
        ui_queue.put(lambda: _handle_success_ui(text))

    def _handle_success_ui(text):
        if not text or not text.strip():
            logger.info("VoiceTyper Callback: Transcription returned only silence. Discarding silently.")
            tray_icon.set_state("idle")
            control_panel.set_state("idle")
            return
            
        logger.info(f"VoiceTyper Callback: Transcription success: '{text}'")
        
        # Paste text globally
        inject_text(text)
        
        # Log to dashboard text and history
        control_panel.set_last_transcription(text)
        
        # Set success (which auto-dismisses to idle)
        tray_icon.set_state("success")
        control_panel.set_state("success")
        
        # Schedule dashboard idle reset in 1.2 seconds to match tray
        root.after(1200, lambda: control_panel.set_state("idle") if control_panel.current_state == "success" else None)

    def on_transcription_error(error):
        ui_queue.put(lambda: _handle_error_ui(error))

    def _handle_error_ui(error):
        logger.error(f"VoiceTyper Callback: Transcription failed: {error}")
        show_toast(
            "Erro de Transcrição",
            "Não foi possível processar o áudio ditado offline.",
            is_error=True
        )
        tray_icon.set_state("error")
        control_panel.set_state("error")
        root.after(2000, lambda: control_panel.set_state("idle") if control_panel.current_state == "error" else None)

    # 6. Instantiate managers
    hotkey_manager = HotkeyManager(config, on_start_recording, on_stop_recording, logger=logger)
    
    # Synchronization helpers for Manual Dictation button in Dashboard
    def sync_start_recording_state(mode="toggle"):
        hotkey_manager.is_recording = True
        hotkey_manager.recording_mode = mode
        on_start_recording(mode)
        
    def sync_stop_recording_state():
        hotkey_manager.force_reset_state()
        on_stop_recording()

    def handle_manual_toggle_dictation():
        """Triggered when the user clicks the dashboard's massive mic button."""
        if not hotkey_manager.is_recording:
            logger.info("VoiceTyper: Manual Dashboard button clicked. Starting dictation...")
            sync_start_recording_state("toggle")
        else:
            logger.info("VoiceTyper: Manual Dashboard button clicked. Stopping dictation...")
            sync_stop_recording_state()

    # System Tray Context Menu Callbacks
    def handle_open_panel():
        ui_queue.put(control_panel.show_window)

    def handle_open_settings():
        ui_queue.put(lambda: SettingsPanel(config, handle_settings_saved, whisper_engine=whisper_engine, logger=logger).show())

    def handle_settings_saved(new_config):
        logger.info("VoiceTyper Callback: Reloading configurations in active modules...")
        hotkey_manager.update_config(new_config)
        whisper_engine.update_config(new_config)
        audio_capture.config = new_config
        ui_queue.put(control_panel.hot_reload_shortcuts_label)

    def handle_exit_app():
        logger.info("VoiceTyper: Cleaning up and exiting application...")
        hotkey_manager.stop()
        audio_capture.terminate()
        os._exit(0)

    # Create visual Control Panel Dashboard
    # Restore the hidden root to build the panel inside it
    root.deiconify()
    control_panel = ControlPanelDashboard(
        root=root,
        config_manager=config,
        on_toggle_dictation=handle_manual_toggle_dictation,
        on_open_settings=handle_open_settings,
        on_exit_app=handle_exit_app,
        logger=logger
    )
    
    # If starting minimized, hide dashboard window instantly
    if is_minimized_arg:
        root.withdraw()
        logger.info("VoiceTyper: Initialized in minimized system tray mode.")

    # Create Tray Icon Manager
    tray_icon = TrayIconManager(
        config_manager=config,
        on_open_panel=handle_open_panel,
        on_open_settings=handle_open_settings,
        on_exit_app=handle_exit_app,
        on_language_change=lambda lang: whisper_engine.update_config(config),
        on_startup_toggle=lambda enabled: logger.info(f"Startup dynamic value set to: {enabled}"),
        logger=logger
    )

    # 7. Start App Execution
    # Start background global shortcuts listener
    hotkey_manager.start()
    
    # Load Whisper Model in background thread to prevent GUI lockups on start
    if whisper_engine.is_model_downloaded():
        threading.Thread(target=whisper_engine.load_model, daemon=True).start()
        
    # Start the pystray tray icon loop in background thread
    tray_icon.start()
    
    # Start blocking Tkinter main loop (acts as main process thread runner!)
    root.mainloop()

if __name__ == "__main__":
    main()
