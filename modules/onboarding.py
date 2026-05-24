import os
import time
import queue
import threading
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from modules.notification import show_toast

class OnboardingWizard:
    def __init__(self, root, config_manager, audio_capture, whisper_engine):
        self.root = root
        self.config_manager = config_manager
        self.audio_capture = audio_capture
        self.whisper_engine = whisper_engine
        
        self.completed = False
        self._ui_queue = queue.Queue()

        # UI Colors (Slate Theme)
        self.bg_color = "#1E293B"       # Slate 800
        self.fg_color = "#F8FAFC"       # Slate 50
        self.accent_color = "#3B82F6"   # Blue 500
        self.success_color = "#10B981"  # Emerald 500
        self.card_bg = "#334155"        # Slate 700
        self.text_muted = "#94A3B8"     # Slate 400

    def show(self) -> bool:
        """
        Builds the onboarding UI inside the shared central root window.
        Blocks using tk wait_window so that orchestrator pauses until onboarding is finished/closed.
        Returns True if onboarding completed successfully, False otherwise.
        """
        self.root.deiconify()
        self.root.title("VoiceTyper — Configuração Inicial")
        self.root.geometry("600x480")
        self.root.resizable(False, False)
        self.root.configure(bg=self.bg_color)
        
        # Center the window
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"+{x}+{y}")
        
        # Style
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=self.bg_color, foreground=self.fg_color)
        style.configure("TProgressbar", thickness=15, troughcolor=self.card_bg, background=self.accent_color)
        
        # Container frame
        self.container = tk.Frame(self.root, bg=self.bg_color, padx=30, pady=30)
        self.container.pack(fill=tk.BOTH, expand=True)
        
        # Launch Step 1
        self.show_welcome_frame()
        self._start_ui_poll()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Wait for the container frame to be destroyed or completed
        # This keeps the onboarding blocking without spawning multiple event loops
        self.root.wait_window(self.container)
        
        return self.completed

    def _start_ui_poll(self):
        try:
            while True:
                callback = self._ui_queue.get_nowait()
                callback()
        except queue.Empty:
            pass
        if self.container.winfo_exists():
            self.root.after(50, self._start_ui_poll)

    def clear_container(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def create_header(self, title, subtitle):
        header_frame = tk.Frame(self.container, bg=self.bg_color)
        header_frame.pack(fill=tk.X, pady=(0, 20))
        
        title_lbl = tk.Label(
            header_frame, text=title, font=("Segoe UI", 20, "bold"),
            bg=self.bg_color, fg=self.fg_color
        )
        title_lbl.pack(anchor="w")
        
        sub_lbl = tk.Label(
            header_frame, text=subtitle, font=("Segoe UI", 11),
            bg=self.bg_color, fg=self.text_muted
        )
        sub_lbl.pack(anchor="w", pady=(5, 0))

    def show_welcome_frame(self):
        self.clear_container()
        self.create_header("Bem-vindo ao VoiceTyper!", "Seu teclado global de digitação por voz offline.")
        
        card = tk.Frame(self.container, bg=self.card_bg, padx=25, pady=25, bd=0)
        card.pack(fill=tk.BOTH, expand=True, pady=10)
        
        intro_text = (
            "Com o VoiceTyper, você pode ditar textos em qualquer campo de texto "
            "do Windows usando apenas a sua voz.\n\n"
            "• 🧠 100% Offline: Privacidade total. Nada sai do seu computador.\n"
            "• ⚡ Instantâneo: Transcrição rápida e injeção direta via atalhos.\n"
            "• 🎙️ Dois modos: Pressione e fale (Toggle) ou Segure para falar (Push-to-Talk)."
        )
        
        intro_lbl = tk.Label(
            card, text=intro_text, font=("Segoe UI", 11),
            bg=self.card_bg, fg=self.fg_color, justify=tk.LEFT, wraplength=480
        )
        intro_lbl.pack(anchor="w")
        
        btn_frame = tk.Frame(self.container, bg=self.bg_color)
        btn_frame.pack(fill=tk.X, pady=(20, 0))
        
        next_btn = tk.Button(
            btn_frame, text="Iniciar Configuração ➔", font=("Segoe UI", 11, "bold"),
            bg=self.accent_color, fg=self.fg_color, activebackground="#2563EB",
            activeforeground=self.fg_color, bd=0, padx=20, pady=8, cursor="hand2",
            command=self.show_microphone_frame
        )
        next_btn.pack(side=tk.RIGHT)

    def show_microphone_frame(self):
        self.clear_container()
        self.create_header("Teste de Microfone", "Vamos certificar de que seu microfone está funcionando.")
        
        card = tk.Frame(self.container, bg=self.card_bg, padx=25, pady=25)
        card.pack(fill=tk.BOTH, expand=True, pady=10)
        
        instruction_lbl = tk.Label(
            card, text="Fale algo no microfone para vermos o sinal de áudio:",
            font=("Segoe UI", 11), bg=self.card_bg, fg=self.fg_color
        )
        instruction_lbl.pack(anchor="w", pady=(0, 15))
        
        self.vu_canvas = tk.Canvas(card, height=24, bg="#1E293B", highlightthickness=0)
        self.vu_canvas.pack(fill=tk.X, pady=10)
        
        self.vu_bar = self.vu_canvas.create_rectangle(0, 0, 0, 24, fill=self.accent_color, width=0)
        
        self.mic_status_lbl = tk.Label(
            card, text="Aguardando áudio...", font=("Segoe UI", 11, "italic"),
            bg=self.card_bg, fg=self.text_muted
        )
        self.mic_status_lbl.pack(anchor="w", pady=(10, 0))
        
        btn_frame = tk.Frame(self.container, bg=self.bg_color)
        btn_frame.pack(fill=tk.X, pady=(20, 0))
        
        self.mic_success = False
        self.mic_checking = True

        self.mic_next_btn = tk.Button(
            btn_frame, text="Avançar ➔", font=("Segoe UI", 11, "bold"),
            bg=self.accent_color, fg=self.fg_color, activebackground="#2563EB",
            activeforeground=self.fg_color, bd=0, padx=20, pady=8, cursor="hand2",
            state=tk.DISABLED, command=self.stop_mic_and_goto_download
        )
        self.mic_next_btn.pack(side=tk.RIGHT)

        threading.Thread(target=self._run_mic_test, daemon=True).start()

    def _run_mic_test(self):
        def vu_callback(rms):
            if not self.mic_checking:
                return
            def update():
                canvas_width = self.vu_canvas.winfo_width()
                ratio = min(rms / 8000.0, 1.0)
                fill_width = canvas_width * ratio
                self.vu_canvas.coords(self.vu_bar, 0, 0, fill_width, 24)
                if rms > 150.0 and not self.mic_success:
                    self.mic_success = True
                    self._enable_mic_success_ui()
            self._ui_queue.put(update)
        self.audio_capture.test_microphone_level(duration=15.0, callback=vu_callback)

    def _enable_mic_success_ui(self):
        self.mic_status_lbl.config(
            text="Microfone detectado com sucesso! 🎙️✨",
            fg=self.success_color, font=("Segoe UI", 11, "bold")
        )
        self.mic_next_btn.config(state=tk.NORMAL)

    def stop_mic_and_goto_download(self):
        self.mic_checking = False
        self.show_download_frame()

    def show_download_frame(self):
        self.clear_container()
        self.create_header("Mecanismo Whisper Offline", "Baixando o modelo inteligente de transcrição offline.")
        
        card = tk.Frame(self.container, bg=self.card_bg, padx=25, pady=25)
        card.pack(fill=tk.BOTH, expand=True, pady=10)
        
        if self.whisper_engine.is_model_downloaded():
            desc_text = (
                "Excelente! O modelo de voz Whisper Local (small) já se encontra "
                "baixado no seu computador. Você pode pular o download!\n\n"
                "⚡ Pronto para uso offline imediato."
            )
            desc_lbl = tk.Label(
                card, text=desc_text, font=("Segoe UI", 11),
                bg=self.card_bg, fg=self.fg_color, justify=tk.LEFT, wraplength=480
            )
            desc_lbl.pack(anchor="w", pady=(0, 20))
            
            btn_frame = tk.Frame(self.container, bg=self.bg_color)
            btn_frame.pack(fill=tk.X, pady=(20, 0))
            
            next_btn = tk.Button(
                btn_frame, text="Avançar ➔", font=("Segoe UI", 11, "bold"),
                bg=self.accent_color, fg=self.fg_color, activebackground="#2563EB",
                activeforeground=self.fg_color, bd=0, padx=20, pady=8, cursor="hand2",
                command=self.show_shortcuts_frame
            )
            next_btn.pack(side=tk.RIGHT)
        else:
            desc_text = (
                "Para transcrever offline, precisamos baixar o modelo Whisper 'small' (~460MB).\n"
                "O download será realizado diretamente da Hugging Face e armazenado no seu perfil.\n"
                "Isso é feito apenas UMA VEZ na instalação."
            )
            self.dl_desc_lbl = tk.Label(
                card, text=desc_text, font=("Segoe UI", 10),
                bg=self.card_bg, fg=self.fg_color, justify=tk.LEFT, wraplength=480
            )
            self.dl_desc_lbl.pack(anchor="w", pady=(0, 15))
            
            self.progress_bar = ttk.Progressbar(card, orient="horizontal", mode="determinate")
            self.progress_bar.pack(fill=tk.X, pady=10)
            
            self.progress_lbl = tk.Label(
                card, text="Modelo não baixado.", font=("Segoe UI", 10),
                bg=self.card_bg, fg=self.text_muted
            )
            self.progress_lbl.pack(anchor="w")
            
            self.dl_btn_frame = tk.Frame(self.container, bg=self.bg_color)
            self.dl_btn_frame.pack(fill=tk.X, pady=(20, 0))
            
            self.start_dl_btn = tk.Button(
                self.dl_btn_frame, text="Iniciar Download 📥", font=("Segoe UI", 11, "bold"),
                bg=self.accent_color, fg=self.fg_color, activebackground="#2563EB",
                activeforeground=self.fg_color, bd=0, padx=20, pady=8, cursor="hand2",
                command=self.start_model_download
            )
            self.start_dl_btn.pack(side=tk.RIGHT)

    def start_model_download(self):
        self.start_dl_btn.config(state=tk.DISABLED, text="Baixando...")
        self.dl_desc_lbl.config(text="Fazendo download do modelo de 460MB. Por favor, aguarde...")
        
        def on_progress(percent, current, total):
            def update_ui():
                self.progress_bar["value"] = percent
                current_mb = current / (1024 * 1024)
                total_mb = total / (1024 * 1024)
                self.progress_lbl.config(
                    text=f"Download: {percent:.1f}% ({current_mb:.1f}MB / {total_mb:.1f}MB)",
                    fg=self.fg_color
                )
            self._ui_queue.put(update_ui)

        def download_thread():
            try:
                self.whisper_engine.download_model_with_progress(on_progress)
                self._ui_queue.put(self._on_download_success)
            except Exception as e:
                def show_err():
                    messagebox.showerror("Erro de Download", f"Ocorreu um erro ao baixar o modelo:\n{e}\n\nVerifique sua internet.")
                    self.start_dl_btn.config(state=tk.NORMAL, text="Iniciar Download 📥")
                self._ui_queue.put(show_err)
                
        threading.Thread(target=download_thread, daemon=True).start()

    def _on_download_success(self):
        self.progress_lbl.config(text="Download concluído com sucesso! 🎉", fg=self.success_color, font=("Segoe UI", 10, "bold"))
        self.progress_bar["value"] = 100
        
        for w in self.dl_btn_frame.winfo_children():
            w.destroy()
            
        next_btn = tk.Button(
            self.dl_btn_frame, text="Avançar ➔", font=("Segoe UI", 11, "bold"),
            bg=self.success_color, fg=self.fg_color, activebackground="#059669",
            activeforeground=self.fg_color, bd=0, padx=20, pady=8, cursor="hand2",
            command=self.show_shortcuts_frame
        )
        next_btn.pack(side=tk.RIGHT)

    def show_shortcuts_frame(self):
        self.clear_container()
        self.create_header("Atalhos do Teclado", "Atalhos globais configurados para o VoiceTyper.")
        
        card = tk.Frame(self.container, bg=self.card_bg, padx=25, pady=25)
        card.pack(fill=tk.BOTH, expand=True, pady=10)
        
        sc_toggle = self.config_manager.get("hotkey_toggle", "ctrl+alt+v").upper()
        sc_ptt = self.config_manager.get("hotkey_ptt", "ctrl+alt+space").upper()
        sc_ptt = sc_ptt.replace("SPACE", "ESPAÇO")
        
        t_label = tk.Label(card, text="1. Gravação Contínua (Toggle)", font=("Segoe UI", 11, "bold"), bg=self.card_bg, fg=self.fg_color)
        t_label.pack(anchor="w")
        
        t_box = tk.Label(card, text=f"  Pressione {sc_toggle} para iniciar gravação. Pressione novamente para encerrar e transcrever.", 
                         font=("Segoe UI", 10), bg=self.card_bg, fg=self.text_muted, justify=tk.LEFT, wraplength=460)
        t_box.pack(anchor="w", pady=(2, 15))
        
        p_label = tk.Label(card, text="2. Gravação por Pressão (Push-to-Talk)", font=("Segoe UI", 11, "bold"), bg=self.card_bg, fg=self.fg_color)
        p_label.pack(anchor="w")
        
        p_box = tk.Label(card, text=f"  Segure {sc_ptt} para gravar e solte-o para transcrever e injetar instantaneamente.", 
                         font=("Segoe UI", 10), bg=self.card_bg, fg=self.text_muted, justify=tk.LEFT, wraplength=460)
        p_box.pack(anchor="w", pady=(2, 15))
        
        info_lbl = tk.Label(card, text="Nota: Você pode alterar esses atalhos a qualquer momento no painel de configurações.",
                            font=("Segoe UI", 9, "italic"), bg=self.card_bg, fg=self.accent_color, justify=tk.LEFT, wraplength=460)
        info_lbl.pack(anchor="w")
        
        btn_frame = tk.Frame(self.container, bg=self.bg_color)
        btn_frame.pack(fill=tk.X, pady=(20, 0))
        
        finish_btn = tk.Button(
            btn_frame, text="Concluir e Iniciar ➔", font=("Segoe UI", 11, "bold"),
            bg=self.success_color, fg=self.fg_color, activebackground="#059669",
            activeforeground=self.fg_color, bd=0, padx=25, pady=8, cursor="hand2",
            command=self.finish_onboarding
        )
        finish_btn.pack(side=tk.RIGHT)

    def finish_onboarding(self):
        self.completed = True
        
        # Persist onboarding status
        self.config_manager["onboarding_completed"] = True
        if hasattr(self.config_manager, "save"):
            self.config_manager.save()
            
        show_toast(
            "VoiceTyper Inicializado!",
            "O VoiceTyper está rodando silenciosamente na bandeja do sistema. Use Ctrl+Alt+V para ditar!"
        )
        
        # Destroy the onboarding container to exit root.wait_window
        self.container.destroy()

    def on_close(self):
        if not self.completed:
            if messagebox.askyesno("Sair", "Deseja cancelar a configuração inicial? O app será fechado."):
                self.completed = False
                # Destroy container to let orchestrator exit
                self.container.destroy()
                self.root.destroy()
