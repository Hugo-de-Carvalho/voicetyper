import os
import sys
import threading
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox

class SettingsPanel:
    def __init__(self, config_manager, on_save_callback, whisper_engine=None, logger=None):
        self.config_manager = config_manager
        self.on_save_callback = on_save_callback
        self.whisper_engine = whisper_engine
        self.logger = logger
        
        self.root = None
        
        # UI Colors (Match onboarding theme)
        self.bg_color = "#1E293B"       # Slate 800
        self.fg_color = "#F8FAFC"       # Slate 50
        self.accent_color = "#3B82F6"   # Blue 500
        self.success_color = "#10B981"  # Emerald 500
        self.card_bg = "#334155"        # Slate 700
        self.text_muted = "#94A3B8"     # Slate 400

    def show(self):
        """
        Launches the settings Tkinter GUI window.
        If a window is already open, brings it to focus.
        """
        if self.root is not None:
            try:
                self.root.lift()
                self.root.focus_force()
                return
            except Exception:
                self.root = None
                
        self.root = tk.Toplevel()
        self.root.title("VoiceTyper — Configurações")
        self.root.geometry("540x680")
        self.root.resizable(False, False)
        self.root.configure(bg=self.bg_color)
        
        # Center the window on screen
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"+{x}+{y}")
        
        # Setup styles
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=self.bg_color, foreground=self.fg_color)
        style.configure("TLabel", background=self.bg_color, foreground=self.fg_color, font=("Segoe UI", 10))
        style.configure("TCombobox", fieldbackground=self.card_bg, background=self.card_bg, foreground=self.fg_color)
        
        # Main Frame
        container = tk.Frame(self.root, bg=self.bg_color, padx=25, pady=25)
        container.pack(fill=tk.BOTH, expand=True)
        
        # Title Header
        header = tk.Label(
            container, text="⚙️ Configurações do VoiceTyper",
            font=("Segoe UI", 16, "bold"), bg=self.bg_color, fg=self.fg_color
        )
        header.pack(anchor="w", pady=(0, 20))
        
        # Form Container (Scrollable or simple frame is fine since size is fixed)
        form = tk.Frame(container, bg=self.bg_color)
        form.pack(fill=tk.BOTH, expand=True)
        
        # 1. Language Combo
        tk.Label(form, text="Idioma de Transcrição:", font=("Segoe UI", 10, "bold"), bg=self.bg_color, fg=self.fg_color).grid(row=0, column=0, sticky="w", pady=8)
        self.lang_var = tk.StringVar(value=self.config_manager.get("language", "pt"))
        self.lang_combo = ttk.Combobox(form, textvariable=self.lang_var, state="readonly", values=["pt", "en"], width=15)
        self.lang_combo.grid(row=0, column=1, sticky="w", padx=15, pady=8)
        self.lang_combo.bind("<<ComboboxSelected>>", lambda e: self._on_lang_combo_select())
        
        # 2. Whisper Model Combo
        tk.Label(form, text="Modelo do Whisper:", font=("Segoe UI", 10, "bold"), bg=self.bg_color, fg=self.fg_color).grid(row=1, column=0, sticky="w", pady=8)
        self.model_var = tk.StringVar(value=self.config_manager.get("model", "small"))
        self.model_combo = ttk.Combobox(form, textvariable=self.model_var, state="readonly", values=["tiny", "base", "small", "medium", "large-v3"], width=15)
        self.model_combo.grid(row=1, column=1, sticky="w", padx=15, pady=8)
        self.model_combo.bind("<<ComboboxSelected>>", lambda e: self._update_model_info())

        self.model_descriptions = {
            "tiny": "~75MB | Muito rapido, baixa precisao. Bom para testes rapidos.",
            "base": "~140MB | Rapido, precisao razoavel. Uso casual em CPU.",
            "small": "~460MB | Equilibrado. Boa precisao em CPU. (Recomendado)",
            "medium": "~1.5GB | Alta precisao, lento em CPU. Ideal com GPU.",
            "large-v3": "~3GB | Maxima precisao, exige GPU dedicada com CUDA.",
        }

        self.model_info_lbl = tk.Label(
            form, text=self.model_descriptions.get(self.model_var.get(), ""),
            font=("Segoe UI", 9, "italic"), bg=self.bg_color, fg=self.text_muted,
            wraplength=480, justify=tk.LEFT
        )
        self.model_info_lbl.grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 10))
        
        # Divider Line
        ttk.Separator(form, orient="horizontal").grid(row=3, column=0, columnspan=2, sticky="ew", pady=15)
        
        # 3. Toggle Hotkey Entry
        tk.Label(form, text="Atalho Contínuo (Toggle):", font=("Segoe UI", 10, "bold"), bg=self.bg_color, fg=self.fg_color).grid(row=4, column=0, sticky="w", pady=8)
        self.toggle_entry = tk.Entry(form, bg=self.card_bg, fg=self.fg_color, bd=0, insertbackground=self.fg_color, font=("Segoe UI", 10), width=20)
        self.toggle_entry.insert(0, self.config_manager.get("hotkey_toggle", "ctrl+alt+v"))
        self.toggle_entry.grid(row=4, column=1, sticky="w", padx=15, pady=8)
        
        # 4. PTT Hotkey Entry
        tk.Label(form, text="Atalho Push-to-Talk (PTT):", font=("Segoe UI", 10, "bold"), bg=self.bg_color, fg=self.fg_color).grid(row=5, column=0, sticky="w", pady=8)
        self.ptt_entry = tk.Entry(form, bg=self.card_bg, fg=self.fg_color, bd=0, insertbackground=self.fg_color, font=("Segoe UI", 10), width=20)
        self.ptt_entry.insert(0, self.config_manager.get("hotkey_ptt", "ctrl+alt+space"))
        self.ptt_entry.grid(row=5, column=1, sticky="w", padx=15, pady=8)
        
        # Hotkey Info
        hk_info = tk.Label(
            form, text="Use atalhos combinados separados por '+' (ex: ctrl+alt+v, shift+alt+space).",
            font=("Segoe UI", 8, "italic"), bg=self.bg_color, fg=self.text_muted
        )
        hk_info.grid(row=6, column=0, columnspan=2, sticky="w", pady=(0, 10))
        
        # Divider Line
        ttk.Separator(form, orient="horizontal").grid(row=7, column=0, columnspan=2, sticky="ew", pady=15)
        
        # 5. Silence Threshold Slider
        tk.Label(form, text="Limiar de Silêncio (RMS):", font=("Segoe UI", 10, "bold"), bg=self.bg_color, fg=self.fg_color).grid(row=8, column=0, sticky="w", pady=8)
        self.thresh_var = tk.IntVar(value=self.config_manager.get("silence_threshold", 500))
        self.thresh_scale = tk.Scale(form, from_=100, to=2000, resolution=50, orient=tk.HORIZONTAL, variable=self.thresh_var, bg=self.bg_color, fg=self.fg_color, highlightthickness=0, activebackground=self.accent_color, font=("Segoe UI", 8), width=12)
        self.thresh_scale.grid(row=8, column=1, sticky="ew", padx=15, pady=8)
        
        # 6. Silence Duration Slider
        tk.Label(form, text="Duração do Silêncio (s):", font=("Segoe UI", 10, "bold"), bg=self.bg_color, fg=self.fg_color).grid(row=9, column=0, sticky="w", pady=8)
        self.dur_var = tk.DoubleVar(value=self.config_manager.get("silence_duration", 3.0))
        self.dur_scale = tk.Scale(form, from_=1.0, to=8.0, resolution=0.5, orient=tk.HORIZONTAL, variable=self.dur_var, bg=self.bg_color, fg=self.fg_color, highlightthickness=0, activebackground=self.accent_color, font=("Segoe UI", 8), width=12)
        self.dur_scale.grid(row=9, column=1, sticky="ew", padx=15, pady=8)
        
        # Divider Line
        ttk.Separator(form, orient="horizontal").grid(row=10, column=0, columnspan=2, sticky="ew", pady=15)
        
        # 7. Start with Windows Checkbox
        self.startup_var = tk.BooleanVar(value=self.config_manager.get("start_with_windows", False))
        self.startup_chk = tk.Checkbutton(
            form, text="Iniciar automaticamente com o Windows", variable=self.startup_var,
            bg=self.bg_color, fg=self.fg_color, activebackground=self.bg_color,
            activeforeground=self.fg_color, selectcolor=self.card_bg, font=("Segoe UI", 10),
            highlightthickness=0, bd=0
        )
        self.startup_chk.grid(row=11, column=0, columnspan=2, sticky="w", pady=8)
        
        # Action Buttons Frame
        btn_frame = tk.Frame(container, bg=self.bg_color)
        btn_frame.pack(fill=tk.X, pady=(20, 0))
        
        cancel_btn = tk.Button(
            btn_frame, text="Cancelar", font=("Segoe UI", 10),
            bg=self.card_bg, fg=self.fg_color, activebackground="#475569",
            activeforeground=self.fg_color, bd=0, padx=18, pady=10, cursor="hand2",
            command=self._close_window
        )
        cancel_btn.pack(side=tk.LEFT)

        save_btn = tk.Button(
            btn_frame, text="Salvar Alteracoes", font=("Segoe UI", 12, "bold"),
            bg=self.success_color, fg=self.fg_color, activebackground="#059669",
            activeforeground=self.fg_color, bd=0, padx=25, pady=10, cursor="hand2",
            command=self._save_settings
        )
        save_btn.pack(side=tk.RIGHT)
        
        self.root.protocol("WM_DELETE_WINDOW", self._close_window)

    def _on_lang_combo_select(self):
        pass

    def _update_model_info(self):
        desc = self.model_descriptions.get(self.model_var.get(), "")
        self.model_info_lbl.config(text=desc)

    def _save_settings(self):
        """Validates inputs, saves settings, triggers startup registry and fires callbacks."""
        toggle_hk = self.toggle_entry.get().strip().lower()
        ptt_hk = self.ptt_entry.get().strip().lower()

        if not toggle_hk or not ptt_hk:
            messagebox.showerror("Erro de Validacao", "Os campos de atalho nao podem estar em branco.")
            return

        new_model = self.model_var.get()
        old_model = self.config_manager.get("model", "small")

        if new_model != old_model and self.whisper_engine:
            orig_model = self.whisper_engine.model_size
            self.whisper_engine.model_size = new_model
            if not self.whisper_engine.is_model_downloaded():
                self.whisper_engine.model_size = orig_model
                self._start_model_download(new_model)
                return

        self._finalize_save()

    def _start_model_download(self, model_name):
        """Shows a download progress overlay for a model that hasn't been downloaded yet."""
        model_descs = {
            "tiny": "~75MB", "base": "~140MB", "small": "~460MB",
            "medium": "~1.5GB", "large-v3": "~3GB",
        }
        size_str = model_descs.get(model_name, "")

        self.dl_window = tk.Toplevel(self.root)
        self.dl_window.title("Baixando Modelo Whisper")
        self.dl_window.geometry("460x200")
        self.dl_window.resizable(False, False)
        self.dl_window.configure(bg=self.bg_color)
        self.dl_window.transient(self.root)
        self.dl_window.grab_set()

        self.dl_window.update_idletasks()
        x = (self.dl_window.winfo_screenwidth() // 2) - 230
        y = (self.dl_window.winfo_screenheight() // 2) - 100
        self.dl_window.geometry(f"+{x}+{y}")

        frame = tk.Frame(self.dl_window, bg=self.bg_color, padx=25, pady=20)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            frame, text=f"Baixando modelo '{model_name}' ({size_str})...",
            font=("Segoe UI", 11, "bold"), bg=self.bg_color, fg=self.fg_color
        ).pack(anchor="w", pady=(0, 5))

        tk.Label(
            frame, text="Por favor, aguarde. Isso e feito apenas uma vez por modelo.",
            font=("Segoe UI", 9), bg=self.bg_color, fg=self.text_muted
        ).pack(anchor="w", pady=(0, 12))

        style = ttk.Style()
        style.configure("DL.TProgressbar", thickness=18, troughcolor=self.card_bg, background=self.accent_color)
        self.dl_progress = ttk.Progressbar(frame, orient="horizontal", mode="determinate", style="DL.TProgressbar")
        self.dl_progress.pack(fill=tk.X, pady=5)

        self.dl_status_lbl = tk.Label(
            frame, text="Iniciando download...", font=("Segoe UI", 9),
            bg=self.bg_color, fg=self.text_muted
        )
        self.dl_status_lbl.pack(anchor="w", pady=(5, 0))

        self.dl_window.protocol("WM_DELETE_WINDOW", lambda: None)

        self._dl_state = {"percent": 0, "current": 0, "total": 0, "done": False, "error": None}

        if self.logger:
            self.logger.info(f"SettingsPanel: _start_model_download called for '{model_name}'")

        def on_progress(percent, current, total):
            self._dl_state["percent"] = percent
            self._dl_state["current"] = current
            self._dl_state["total"] = total

        def download_thread():
            if self.logger:
                self.logger.info("SettingsPanel: download_thread STARTED")
            try:
                self.whisper_engine.model_size = model_name
                if self.logger:
                    self.logger.info(f"SettingsPanel: calling download_model_with_progress for {model_name}")
                self.whisper_engine.download_model_with_progress(on_progress)
                if self.logger:
                    self.logger.info("SettingsPanel: download_model_with_progress FINISHED OK")
                self._dl_state["done"] = True
            except Exception as e:
                if self.logger:
                    self.logger.error(f"SettingsPanel: download_thread EXCEPTION: {e}")
                import traceback
                traceback.print_exc()
                self._dl_state["error"] = str(e)

        def poll_dl_progress():
            if self.logger:
                self.logger.info(f"SettingsPanel: poll_dl_progress state={self._dl_state}")
            s = self._dl_state
            if s["total"] > 0:
                self.dl_progress["value"] = s["percent"]
                cur_mb = s["current"] / (1024 * 1024)
                tot_mb = s["total"] / (1024 * 1024)
                self.dl_status_lbl.config(
                    text=f"Download: {s['percent']:.1f}% ({cur_mb:.1f}MB / {tot_mb:.1f}MB)"
                )

            if s["done"]:
                self.dl_window.destroy()
                self.model_var.set(model_name)
                self._finalize_save()
            elif s["error"]:
                err = s["error"]
                self.dl_window.destroy()
                messagebox.showerror(
                    "Erro de Download",
                    f"Falha ao baixar o modelo '{model_name}':\n{err}\n\nVerifique sua conexao."
                )
            else:
                self.dl_window.after(200, poll_dl_progress)

        threading.Thread(target=download_thread, daemon=True).start()
        self.dl_window.after(200, poll_dl_progress)

    def _finalize_save(self):
        """Commits all settings to config and closes the window."""
        toggle_hk = self.toggle_entry.get().strip().lower()
        ptt_hk = self.ptt_entry.get().strip().lower()

        self.config_manager["language"] = self.lang_var.get()
        self.config_manager["model"] = self.model_var.get()
        self.config_manager["hotkey_toggle"] = toggle_hk
        self.config_manager["hotkey_ptt"] = ptt_hk
        self.config_manager["silence_threshold"] = self.thresh_var.get()
        self.config_manager["silence_duration"] = self.dur_var.get()

        new_startup = self.startup_var.get()
        self.config_manager["start_with_windows"] = new_startup

        if hasattr(self.config_manager, "save"):
            self.config_manager.save()

        set_startup_in_windows_registry(new_startup, self.logger)

        if self.logger:
            self.logger.info("SettingsPanel: Settings saved and startup registry updated.")

        if self.on_save_callback:
            self.on_save_callback(self.config_manager)

        self._close_window()

    def _close_window(self):
        if self.root:
            self.root.destroy()
            self.root = None

def set_startup_in_windows_registry(enabled: bool, logger=None):
    """
    Sets or deletes the Windows Registry Run key for VoiceTyper to start with Windows.
    Uses Python's built-in winreg module.
    """
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    app_name = "VoiceTyper"
    
    # Determine the execution path
    # If compiled with PyInstaller, use the executable path.
    # Otherwise, use python.exe + main.py script path.
    if getattr(sys, 'frozen', False):
        exe_path = sys.executable
        cmd = f'"{exe_path}"'
    else:
        python_exe = sys.executable
        # Get path of main entry point (assumes C:\...\scratch\voicetyper\main.py)
        main_script = os.path.abspath(sys.argv[0])
        cmd = f'"{python_exe}" "{main_script}" --minimized'
        
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        
        if enabled:
            winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
            if logger:
                logger.info(f"Registry: Configured startup key with command: {cmd}")
        else:
            try:
                winreg.DeleteValue(key, app_name)
                if logger:
                    logger.info("Registry: Deleted startup key.")
            except FileNotFoundError:
                # Key already deleted/absent
                pass
                
        winreg.CloseKey(key)
    except Exception as e:
        if logger:
            logger.error(f"Registry: Failed to modify startup value: {e}")
