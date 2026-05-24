import keyboard
import threading
import time

class HotkeyManager:
    def __init__(self, config, on_start_recording, on_stop_recording, logger=None):
        """
        config: Dict of settings (contains hotkey definitions)
        on_start_recording: Callback function taking 'toggle' or 'ptt' as argument
        on_stop_recording: Callback function to stop recording
        """
        self.config = config
        self.on_start_recording = on_start_recording
        self.on_stop_recording = on_stop_recording
        self.logger = logger
        
        self.hotkey_toggle = self.config.get("hotkey_toggle", "ctrl+alt+v").lower()
        self.hotkey_ptt = self.config.get("hotkey_ptt", "ctrl+alt+space").lower()
        
        self.is_recording = False
        self.recording_mode = None  # 'toggle' or 'ptt'
        
        # State tracking for PTT key releases
        self.ptt_keys = self._parse_hotkey_keys(self.hotkey_ptt)
        self.toggle_keys = self._parse_hotkey_keys(self.hotkey_toggle)
        
        self._hook_active = False

    def _parse_hotkey_keys(self, hotkey_str):
        """Parses a hotkey string like 'ctrl+alt+space' into a set of individual keys."""
        return set(k.strip() for k in hotkey_str.split("+"))

    def start(self):
        """Registers the global keyboard hooks."""
        if self._hook_active:
            return
            
        try:
            # We hook all keyboard events to handle complex PTT combinations robustly
            keyboard.hook(self._on_key_event)
            self._hook_active = True
            if self.logger:
                self.logger.info(f"HotkeyManager: Hooks registered. Toggle: {self.hotkey_toggle}, PTT: {self.hotkey_ptt}")
        except Exception as e:
            if self.logger:
                self.logger.error(f"HotkeyManager: Failed to register hotkeys: {e}")
            raise e

    def stop(self):
        """Unregisters keyboard hooks."""
        if self._hook_active:
            try:
                keyboard.unhook(self._on_key_event)
                self._hook_active = False
            except Exception:
                pass

    def update_config(self, new_config):
        """Updates the active hotkeys from a new config dynamically."""
        self.stop()
        self.config = new_config
        self.hotkey_toggle = self.config.get("hotkey_toggle", "ctrl+alt+v").lower()
        self.hotkey_ptt = self.config.get("hotkey_ptt", "ctrl+alt+space").lower()
        self.ptt_keys = self._parse_hotkey_keys(self.hotkey_ptt)
        self.toggle_keys = self._parse_hotkey_keys(self.hotkey_toggle)
        self.start()

    def _on_key_event(self, event):
        """
        Handles low-level keyboard events to detect hotkey combinations and key releases.
        """
        # Toggle mode detection (on key-down)
        if event.event_type == keyboard.KEY_DOWN:
            # Check if all keys of the toggle combo are pressed
            if all(keyboard.is_pressed(k) for k in self.toggle_keys):
                # Throttle slightly to prevent multiple rapid triggers
                threading.Thread(target=self._handle_toggle_trigger).start()
                return

            # Check if all keys of the PTT combo are pressed
            if all(keyboard.is_pressed(k) for k in self.ptt_keys):
                if not self.is_recording:
                    threading.Thread(target=self._handle_ptt_press).start()
                return

        # PTT key-release detection
        if event.event_type == keyboard.KEY_UP:
            if self.is_recording and self.recording_mode == "ptt":
                # If any of the PTT hotkey keys are released, stop recording
                # To prevent premature stop, we verify if the primary trigger key (e.g. space) was released
                # or if the combo is no longer held down fully.
                if event.name.lower() in self.ptt_keys:
                    threading.Thread(target=self._handle_ptt_release).start()

    def _handle_toggle_trigger(self):
        """Processes a Toggle hotkey trigger."""
        if not self.is_recording:
            self.is_recording = True
            self.recording_mode = "toggle"
            if self.logger:
                self.logger.info("HotkeyManager: Toggle recording started")
            self.on_start_recording("toggle")
        elif self.recording_mode == "toggle":
            self.is_recording = False
            self.recording_mode = None
            if self.logger:
                self.logger.info("HotkeyManager: Toggle recording stopped")
            self.on_stop_recording()

    def _handle_ptt_press(self):
        """Processes a PTT hotkey press trigger."""
        if not self.is_recording:
            self.is_recording = True
            self.recording_mode = "ptt"
            if self.logger:
                self.logger.info("HotkeyManager: PTT recording started")
            self.on_start_recording("ptt")

    def _handle_ptt_release(self):
        """Processes a PTT hotkey release trigger."""
        if self.is_recording and self.recording_mode == "ptt":
            self.is_recording = False
            self.recording_mode = None
            if self.logger:
                self.logger.info("HotkeyManager: PTT recording stopped")
            self.on_stop_recording()

    def force_reset_state(self):
        """Resets the recording state indicators safely."""
        self.is_recording = False
        self.recording_mode = None

# Dry run test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    
    def start_cb(mode):
        print(f"\n[RECORDING STARTED] Mode: {mode}")
        
    def stop_cb():
        print("\n[RECORDING STOPPED]")
        
    cfg = {"hotkey_toggle": "ctrl+alt+v", "hotkey_ptt": "ctrl+alt+space"}
    manager = HotkeyManager(cfg, start_cb, stop_cb, logging.getLogger())
    manager.start()
    
    print("Escutando atalhos. Pressione Ctrl+C no terminal para sair...")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        manager.stop()
        print("Finalizado.")
