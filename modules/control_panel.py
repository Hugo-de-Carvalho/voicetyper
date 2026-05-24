import os
import sys
import time
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import pyperclip
from modules.notification import show_toast

class ControlPanelDashboard:
    def __init__(self, root, config_manager, on_toggle_dictation, on_open_settings, on_exit_app, logger=None):
        self.root = root
        self.config_manager = config_manager
        self.on_toggle_dictation = on_toggle_dictation
        self.on_open_settings = on_open_settings
        self.on_exit_app = on_exit_app
        self.logger = logger
        
        self.current_state = "idle"  # idle, recording, processing, success, error
        
        # Colors (Premium Dark Slate Theme)
        self.bg_color = "#0F172A"       # Slate 900 (Deep background)
        self.card_bg = "#1E293B"        # Slate 800 (Card background)
        self.border_color = "#334155"   # Slate 700
        self.fg_color = "#F8FAFC"       # Slate 50
        self.text_muted = "#94A3B8"     # Slate 400
        self.accent_color = "#3B82F6"   # Blue 500
        
        self.state_colors = {
            "idle": "#64748B",          # Slate Gray
            "recording": "#EF4444",     # Bright Red
            "processing": "#F59E0B",    # Amber
            "success": "#10B981",       # Emerald
            "error": "#F97316"          # Orange
        }

        # Initialize root window settings
        self.root.title("VoiceTyper — Central de Controle")
        self.root.geometry("640x580")
        self.root.resizable(False, False)
        self.root.configure(bg=self.bg_color)
        
        # Center the window
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"+{x}+{y}")
        
        # Handle close intercept (minimize to tray)
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)
        
        self.setup_ui()

    def setup_ui(self):
        # 1. Top Navbar / Custom Tabs
        self.nav_frame = tk.Frame(self.root, bg=self.card_bg, height=55)
        self.nav_frame.pack(fill=tk.X)
        self.nav_frame.pack_propagate(False)
        
        # App Title in Navbar
        app_title = tk.Label(
            self.nav_frame, text="🎙️ VoiceTyper", font=("Segoe UI", 13, "bold"),
            bg=self.card_bg, fg=self.fg_color, padx=20
        )
        app_title.pack(side=tk.LEFT)
        
        # Tab Buttons Frame
        self.tab_frame = tk.Frame(self.nav_frame, bg=self.card_bg)
        self.tab_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(30, 0))
        
        self.tab_panel_btn = tk.Button(
            self.tab_frame, text="Painel Principal", font=("Segoe UI", 10, "bold"),
            bg=self.card_bg, fg=self.fg_color, activebackground=self.card_bg,
            activeforeground=self.fg_color, bd=0, padx=15, cursor="hand2",
            command=lambda: self.switch_tab("panel")
        )
        self.tab_panel_btn.pack(side=tk.LEFT, fill=tk.Y)
        
        self.tab_history_btn = tk.Button(
            self.tab_frame, text="Histórico de Voz", font=("Segoe UI", 10, "bold"),
            bg=self.card_bg, fg=self.text_muted, activebackground=self.card_bg,
            activeforeground=self.fg_color, bd=0, padx=15, cursor="hand2",
            command=lambda: self.switch_tab("history")
        )
        self.tab_history_btn.pack(side=tk.LEFT, fill=tk.Y)
        
        # Visual tab underline highlighter
        self.tab_indicator = tk.Frame(self.nav_frame, bg=self.accent_color, height=3)
        self.tab_indicator.place(x=142, y=52, width=128)
        
        # 2. Main Content Container
        self.content_frame = tk.Frame(self.root, bg=self.bg_color, padx=25, pady=25)
        self.content_frame.pack(fill=tk.BOTH, expand=True)
        
        # Instantiate both tab panels
        self.create_panel_tab()
        self.create_history_tab()
        
        # Default Tab
        self.switch_tab("panel")
        
        # 3. Footer Control Bar
        self.footer = tk.Frame(self.root, bg=self.card_bg, height=50, padx=20)
        self.footer.pack(fill=tk.X, side=tk.BOTTOM)
        self.footer.pack_propagate(False)
        
        # Close to Tray checkbox
        self.close_to_tray_var = tk.BooleanVar(value=True)
        self.close_chk = tk.Checkbutton(
            self.footer, text="Fechar minimiza para bandeja", variable=self.close_to_tray_var,
            bg=self.card_bg, fg=self.text_muted, activebackground=self.card_bg,
            activeforeground=self.fg_color, selectcolor=self.bg_color, font=("Segoe UI", 9),
            highlightthickness=0, bd=0
        )
        self.close_chk.pack(side=tk.LEFT, fill=tk.Y)
        
        # Action buttons
        settings_btn = tk.Button(
            self.footer, text="⚙️ Configurações", font=("Segoe UI", 9, "bold"),
            bg=self.border_color, fg=self.fg_color, activebackground="#475569",
            activeforeground=self.fg_color, bd=0, padx=12, cursor="hand2",
            command=self.on_open_settings
        )
        settings_btn.pack(side=tk.RIGHT, fill=tk.Y, pady=10, padx=(10, 0))
        
        exit_btn = tk.Button(
            self.footer, text="❌ Sair", font=("Segoe UI", 9, "bold"),
            bg="#991B1B", fg=self.fg_color, activebackground="#7F1D1D",
            activeforeground=self.fg_color, bd=0, padx=12, cursor="hand2",
            command=self.on_exit_app
        )
        exit_btn.pack(side=tk.RIGHT, fill=tk.Y, pady=10)

    def create_panel_tab(self):
        """Creates the primary visual dashboard panel."""
        self.panel_frame = tk.Frame(self.content_frame, bg=self.bg_color)
        
        # Large Card
        card = tk.Frame(self.panel_frame, bg=self.card_bg, padx=20, pady=20, highlightbackground=self.border_color, highlightthickness=1)
        card.pack(fill=tk.BOTH, expand=True)
        
        # Status Header Label
        self.status_title_lbl = tk.Label(
            card, text="Aguardando atalho...", font=("Segoe UI", 14, "bold"),
            bg=self.card_bg, fg=self.fg_color
        )
        self.status_title_lbl.pack(pady=(5, 10))
        
        # Huge Circle Dictation Button (Manual dictation trigger)
        # Using a Frame to simulate a beautiful circular button
        self.mic_btn_frame = tk.Frame(card, bg=self.state_colors["idle"], width=110, height=110, padx=2, pady=2)
        self.mic_btn_frame.pack(pady=15)
        self.mic_btn_frame.pack_propagate(False)
        
        self.mic_inner_btn = tk.Button(
            self.mic_btn_frame, text="🎤", font=("Segoe UI", 36),
            bg=self.card_bg, fg=self.state_colors["idle"], activebackground=self.card_bg,
            activeforeground=self.state_colors["idle"], bd=0, cursor="hand2",
            command=self.on_toggle_dictation
        )
        self.mic_inner_btn.pack(fill=tk.BOTH, expand=True)
        
        # Live VU Volume Bar
        self.vu_canvas = tk.Canvas(card, height=14, bg="#0F172A", highlightthickness=0)
        self.vu_canvas.pack(fill=tk.X, padx=40, pady=10)
        self.vu_bar = self.vu_canvas.create_rectangle(0, 0, 0, 14, fill=self.accent_color, width=0)
        
        # Info details
        hk_toggle = self.config_manager.get("hotkey_toggle", "ctrl+alt+v").upper()
        hk_ptt = self.config_manager.get("hotkey_ptt", "ctrl+alt+space").upper().replace("SPACE", "ESPAÇO")
        
        self.info_lbl = tk.Label(
            card, text=f"Atalhos Globais:  Dictar ({hk_toggle})  |  Push-to-Talk ({hk_ptt})",
            font=("Segoe UI", 9), bg=self.card_bg, fg=self.text_muted
        )
        self.info_lbl.pack(pady=(5, 15))
        
        # Last transcription box
        trans_header = tk.Frame(card, bg=self.card_bg)
        trans_header.pack(fill=tk.X)
        
        tk.Label(trans_header, text="Última Transcrição:", font=("Segoe UI", 10, "bold"), bg=self.card_bg, fg=self.fg_color).pack(side=tk.LEFT)
        
        self.copy_btn = tk.Button(
            trans_header, text="📋 Copiar Texto", font=("Segoe UI", 8, "bold"),
            bg=self.border_color, fg=self.fg_color, activebackground="#475569",
            activeforeground=self.fg_color, bd=0, padx=8, pady=3, cursor="hand2",
            command=self.copy_last_transcription
        )
        self.copy_btn.pack(side=tk.RIGHT)
        
        # Scrolled Text Box for last transcript
        self.trans_text = tk.Text(
            card, height=4, bg=self.bg_color, fg=self.fg_color,
            font=("Segoe UI", 11), wrap=tk.WORD, bd=0, padx=12, pady=12,
            highlightbackground=self.border_color, highlightthickness=1
        )
        self.trans_text.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
        self.trans_text.insert(1.0, "Fale algo para ver a transcrição aqui...")
        self.trans_text.config(state=tk.DISABLED)

    def create_history_tab(self):
        """Creates the history scrolling panel tab."""
        self.history_frame = tk.Frame(self.content_frame, bg=self.bg_color)
        
        # Header controls
        hist_header = tk.Frame(self.history_frame, bg=self.bg_color)
        hist_header.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(hist_header, text="Histórico das últimas transcrições:", font=("Segoe UI", 11, "bold"), bg=self.bg_color, fg=self.fg_color).pack(side=tk.LEFT)
        
        clear_btn = tk.Button(
            hist_header, text="🗑️ Limpar Histórico", font=("Segoe UI", 9, "bold"),
            bg="#991B1B", fg=self.fg_color, activebackground="#7F1D1D",
            activeforeground=self.fg_color, bd=0, padx=12, pady=4, cursor="hand2",
            command=self.clear_history
        )
        clear_btn.pack(side=tk.RIGHT)
        
        # Scrollable area
        self.canvas = tk.Canvas(self.history_frame, bg=self.bg_color, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.history_frame, orient="vertical", command=self.canvas.yview)
        
        self.scrollable_frame = tk.Frame(self.canvas, bg=self.bg_color)
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        # Add frame window into Canvas
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        
        # Bind canvas resizing to fill width
        self.canvas.bind('<Configure>', lambda event: self.canvas.itemconfig(self.canvas_window, width=event.width))
        
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Populate initial history cards
        self.refresh_history_ui()

    def switch_tab(self, tab):
        """Switches visual tabs dynamically."""
        if tab == "panel":
            self.history_frame.pack_forget()
            self.panel_frame.pack(fill=tk.BOTH, expand=True)
            self.tab_panel_btn.config(fg=self.fg_color)
            self.tab_history_btn.config(fg=self.text_muted)
            # Move highlighter underline smoothly
            self.tab_indicator.place(x=142, y=52, width=128)
        else:
            self.panel_frame.pack_forget()
            self.history_frame.pack(fill=tk.BOTH, expand=True)
            self.tab_panel_btn.config(fg=self.text_muted)
            self.tab_history_btn.config(fg=self.fg_color)
            # Move highlighter underline smoothly
            self.tab_indicator.place(x=270, y=52, width=128)
            self.refresh_history_ui()

    def set_state(self, state: str):
        """Sets the current visual state of the Dashboard."""
        if state not in self.state_colors:
            return
            
        self.current_state = state
        color = self.state_colors[state]
        
        # Update Mic button container colors
        self.mic_btn_frame.config(bg=color)
        self.mic_inner_btn.config(fg=color, activeforeground=color)
        
        # Update text labels
        status_texts = {
            "idle": "Aguardando atalho...",
            "recording": "Gravando áudio... 🎙️🔴",
            "processing": "Transcrevendo offline... 🧠🟡",
            "success": "Texto injetado com sucesso! ✅💚",
            "error": "Ocorreu um erro no processamento. ❌🟠"
        }
        self.status_title_lbl.config(text=status_texts.get(state, "VoiceTyper Inativo"), fg=self.fg_color if state != "error" else color)
        
        # Reset VU bar for non-recording states
        if state != "recording":
            self.update_vu_level(0)

    def update_vu_level(self, rms):
        """Updates the visual canvas VU level meter bar."""
        canvas_width = self.vu_canvas.winfo_width()
        ratio = min(rms / 8000.0, 1.0)
        fill_width = canvas_width * ratio
        self.vu_canvas.coords(self.vu_bar, 0, 0, fill_width, 14)

    def set_last_transcription(self, text):
        """Appends transcription to main box and stores it in the history configuration list."""
        self.trans_text.config(state=tk.NORMAL)
        self.trans_text.delete(1.0, tk.END)
        self.trans_text.insert(1.0, text)
        self.trans_text.config(state=tk.DISABLED)
        
        # Save transcription to history array in config
        if text and text.strip() and text != "Fale algo para ver a transcrição aqui...":
            history = self.config_manager.get("history", [])
            timestamp = time.strftime("%H:%M:%S  -  %d/%m/%Y")
            history.insert(0, {"timestamp": timestamp, "text": text})
            # Cap at 10 items
            self.config_manager["history"] = history[:10]
            if hasattr(self.config_manager, "save"):
                self.config_manager.save()
                
            self.refresh_history_ui()

    def copy_last_transcription(self):
        text = self.trans_text.get(1.0, tk.END).strip()
        if text and text != "Fale algo para ver a transcrição aqui...":
            pyperclip.copy(text)
            show_toast("Texto Copiado!", "Transcrição copiada para a área de transferência.")

    def refresh_history_ui(self):
        """Repopulates the scrollable list of history cards."""
        # Clear existing cards
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
        history = self.config_manager.get("history", [])
        
        if not history:
            no_hist_lbl = tk.Label(
                self.scrollable_frame, text="Nenhuma transcrição no histórico ainda.",
                font=("Segoe UI", 10, "italic"), bg=self.bg_color, fg=self.text_muted
            )
            no_hist_lbl.pack(pady=40)
            return
            
        # Draw cards
        for i, entry in enumerate(history):
            card = tk.Frame(
                self.scrollable_frame, bg=self.card_bg, padx=15, pady=12,
                highlightbackground=self.border_color, highlightthickness=1
            )
            card.pack(fill=tk.X, pady=6, padx=(2, 10))
            
            # Card Header
            header = tk.Frame(card, bg=self.card_bg)
            header.pack(fill=tk.X)
            
            # Sub-function for copying specific entry
            def make_copy_func(t=entry.get("text", "")):
                return lambda: self._copy_specific_text(t)
                
            copy_btn = tk.Button(
                header, text="📋 Copiar", font=("Segoe UI", 8),
                bg=self.border_color, fg=self.fg_color, activebackground="#475569",
                activeforeground=self.fg_color, bd=0, padx=8, pady=2, cursor="hand2",
                command=make_copy_func()
            )
            copy_btn.pack(side=tk.RIGHT)
            
            tk.Label(
                header, text=entry.get("timestamp", ""), font=("Segoe UI", 9, "bold"),
                bg=self.card_bg, fg=self.text_muted
            ).pack(side=tk.LEFT)
            
            # Text Area
            lbl_text = tk.Label(
                card, text=entry.get("text", ""), font=("Segoe UI", 10),
                bg=self.card_bg, fg=self.fg_color, justify=tk.LEFT, anchor="w",
                wraplength=520
            )
            lbl_text.pack(fill=tk.X, pady=(5, 0))

    def _copy_specific_text(self, text):
        pyperclip.copy(text)
        show_toast("Copiado!", "Texto do histórico copiado.")

    def clear_history(self):
        if messagebox.askyesno("Limpar Histórico", "Deseja realmente apagar todo o histórico de transcrições?"):
            self.config_manager["history"] = []
            if hasattr(self.config_manager, "save"):
                self.config_manager.save()
            self.refresh_history_ui()

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide_window(self):
        if self.close_to_tray_var.get():
            self.root.withdraw()
            # Log minimization
            if self.logger:
                self.logger.info("ControlPanel: Window minimized to system tray.")
        else:
            self.on_exit_app()

    def hot_reload_shortcuts_label(self):
        """Forces updating hotkey description labels when settings change."""
        hk_toggle = self.config_manager.get("hotkey_toggle", "ctrl+alt+v").upper()
        hk_ptt = self.config_manager.get("hotkey_ptt", "ctrl+alt+space").upper().replace("SPACE", "ESPAÇO")
        self.info_lbl.config(text=f"Atalhos Globais:  Dictar ({hk_toggle})  |  Push-to-Talk ({hk_ptt})")
