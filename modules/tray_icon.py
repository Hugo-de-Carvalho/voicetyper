import time
import threading
from PIL import Image, ImageDraw
import pystray

class TrayIconManager:
    def __init__(self, config_manager, on_open_panel, on_open_settings, on_exit_app, on_language_change, on_startup_toggle, logger=None):
        self.config_manager = config_manager
        self.on_open_panel = on_open_panel
        self.on_open_settings = on_open_settings
        self.on_exit_app = on_exit_app
        self.on_language_change = on_language_change
        self.on_startup_toggle = on_startup_toggle
        self.logger = logger
        
        self.icon = None
        self.current_state = "idle"  # idle, recording, processing, success, error
        
        # State tracking for animations
        self._animation_active = False
        self._animation_thread = None
        
        # Generate Pillow images for all states programmatically
        self.icons = self._generate_icons()
        
    def _create_dot_image(self, fill_color, size=64, draw_mic=False) -> Image.Image:
        """Helper to programmatically generate a beautiful flat-design status dot icon."""
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Outer soft glow or border
        border_width = size // 16
        draw.ellipse(
            [border_width, border_width, size - border_width, size - border_width],
            outline="#1E293B", width=2
        )
        
        # Inner active dot
        dot_padding = size // 6
        draw.ellipse(
            [dot_padding, dot_padding, size - dot_padding, size - dot_padding],
            fill=fill_color
        )
        
        # Draw a tiny mic icon inside the dot if specified (for high fidelity!)
        if draw_mic:
            cx, cy = size // 2, size // 2
            # Mic body
            draw.rounded_rectangle([cx - 4, cy - 8, cx + 4, cy + 3], radius=2, fill="#FFFFFF")
            # Mic stand arc
            draw.arc([cx - 8, cy - 3, cx + 8, cy + 5], start=0, end=180, fill="#FFFFFF", width=2)
            # Mic base stem
            draw.line([cx, cy + 5, cx, cy + 9], fill="#FFFFFF", width=2)
            
        return image

    def _generate_icons(self):
        """Generates Pillow images for each of the 5 application states."""
        return {
            "idle": self._create_dot_image("#64748B"),                     # Slate Matte Gray
            "recording_bright": self._create_dot_image("#EF4444", draw_mic=True),  # Pulse Red Bright
            "recording_dim": self._create_dot_image("#991B1B", draw_mic=True),     # Pulse Red Dark
            "processing": self._create_dot_image("#F59E0B"),               # Amber/Yellow
            "success": self._create_dot_image("#10B981"),                  # Emerald Green
            "error": self._create_dot_image("#F97316")                     # Warning Orange
        }

    def start(self):
        """Builds and runs the pystray tray icon in a separate background thread."""
        menu = pystray.Menu(
            pystray.MenuItem(lambda text: self._get_status_text(), action=None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("💻 Painel de Controle", lambda icon, item: self._handle_open_panel(), default=True),
            pystray.MenuItem("⚙️ Configurações", lambda icon, item: self._handle_open_settings()),
            pystray.MenuItem("🌐 Idioma", pystray.Menu(
                pystray.MenuItem("Português (Brasil)", lambda icon, item: self._handle_lang_change("pt"), checked=lambda item: self._is_lang("pt")),
                pystray.MenuItem("English", lambda icon, item: self._handle_lang_change("en"), checked=lambda item: self._is_lang("en"))
            )),
            pystray.MenuItem("🚀 Iniciar com o Windows", lambda icon, item: self._handle_startup_toggle(), checked=lambda item: self._is_startup_enabled()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("❌ Sair", lambda icon, item: self._handle_exit())
        )
        
        self.icon = pystray.Icon(
            "VoiceTyper",
            icon=self.icons["idle"],
            title="VoiceTyper — Teclado por Voz Offline",
            menu=menu
        )
        
        # Start the background animation manager thread
        self._animation_active = True
        self._animation_thread = threading.Thread(target=self._animation_loop, daemon=True)
        self._animation_thread.start()
        
        if self.logger:
            self.logger.info("TrayIcon: Starting detached background loop...")
            
        # Start pystray loop in an asynchronous background thread
        # This keeps the main thread free for the Tkinter event loop!
        threading.Thread(target=self.icon.run, daemon=True).start()

    def set_state(self, state: str):
        """Sets the current visual state of the application."""
        if state not in ["idle", "recording", "processing", "success", "error"]:
            return
            
        self.current_state = state
        
        # Instantly update icon for non-animated states
        if state == "idle":
            self.icon.icon = self.icons["idle"]
        elif state == "processing":
            self.icon.icon = self.icons["processing"]
        elif state == "success":
            self.icon.icon = self.icons["success"]
            # Auto-dismiss success to idle after 1.2 seconds
            threading.Thread(target=self._delayed_state_reset, args=("idle", 1.2), daemon=True).start()
        elif state == "error":
            self.icon.icon = self.icons["error"]
            # Auto-dismiss error to idle after 2.0 seconds
            threading.Thread(target=self._delayed_state_reset, args=("idle", 2.0), daemon=True).start()

    def _delayed_state_reset(self, target_state, delay):
        """Resets the state back to target_state after a specific duration."""
        time.sleep(delay)
        if self.current_state in ["success", "error"] and target_state == "idle":
            self.set_state("idle")

    def _animation_loop(self):
        """Handles background animations (like red pulsing for recording)."""
        pulse_bright = True
        while self._animation_active:
            try:
                if self.current_state == "recording":
                    self.icon.icon = self.icons["recording_bright" if pulse_bright else "recording_dim"]
                    pulse_bright = not pulse_bright
                time.sleep(0.5)
            except Exception:
                time.sleep(1.0)

    def stop(self):
        """Stops tray icon and animation loops safely."""
        self._animation_active = False
        if self.icon:
            self.icon.stop()

    # Callback Redirection Helpers
    def _get_status_text(self) -> str:
        state_labels = {
            "idle": "▶ Status: Aguardando atalho...",
            "recording": "🎙️ Status: Gravando áudio...",
            "processing": "🧠 Status: Transcrevendo...",
            "success": "✅ Status: Texto injetado!",
            "error": "❌ Status: Ocorreu um erro."
        }
        return state_labels.get(self.current_state, "▶ Status: Inativo")

    def _handle_open_panel(self):
        if self.on_open_panel:
            self.on_open_panel()

    def _handle_open_settings(self):
        if self.on_open_settings:
            self.on_open_settings()

    def _handle_exit(self):
        self.stop()
        if self.on_exit_app:
            self.on_exit_app()

    def _is_lang(self, lang) -> bool:
        return self.config_manager.get("language", "pt") == lang

    def _handle_lang_change(self, lang):
        self.config_manager["language"] = lang
        if hasattr(self.config_manager, "save"):
            self.config_manager.save()
        if self.on_language_change:
            self.on_language_change(lang)

    def _is_startup_enabled(self) -> bool:
        return bool(self.config_manager.get("start_with_windows", False))

    def _handle_startup_toggle(self):
        new_val = not self._is_startup_enabled()
        self.config_manager["start_with_windows"] = new_val
        if hasattr(self.config_manager, "save"):
            self.config_manager.save()
        if self.on_startup_toggle:
            self.on_startup_toggle(new_val)
