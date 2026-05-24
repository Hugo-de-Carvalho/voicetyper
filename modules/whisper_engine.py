import os
import sys
import threading
import traceback
from faster_whisper import WhisperModel

from tqdm.auto import tqdm as base_tqdm

class WhisperEngine:
    def __init__(self, config, logger=None):
        self.config = config
        self.logger = logger
        
        self.model_size = self.config.get("model", "small")
        self.language = self.config.get("language", "pt")
        
        # We store models in local user profile ~/.voicetyper/models/
        self.models_dir = os.path.join(os.path.expanduser("~"), ".voicetyper", "models")
        os.makedirs(self.models_dir, exist_ok=True)
        
        self.model = None
        self._load_lock = threading.Lock()

    def get_model_path(self) -> str:
        """Returns the local path where this model is cached/downloaded."""
        return os.path.join(self.models_dir, f"faster-whisper-{self.model_size}")

    def is_model_downloaded(self) -> bool:
        """Checks if the Whisper model is already downloaded locally."""
        model_path = self.get_model_path()
        # A valid faster-whisper model dir must contain model.bin and config.json
        model_bin = os.path.join(model_path, "model.bin")
        config_json = os.path.join(model_path, "config.json")
        return os.path.exists(model_bin) and os.path.exists(config_json)

    def download_model_with_progress(self, progress_callback):
        """
        Downloads the model using huggingface_hub snapshot_download.
        Passes a custom tqdm_class to snapshot_download that reports byte-level
        progress back to the caller via progress_callback(percent, current, total).
        """
        model_path = self.get_model_path()
        repo_id = f"Systran/faster-whisper-{self.model_size}"

        class ProgressTqdm(base_tqdm):
            def __init__(self, *args, **kwargs):
                kwargs.pop("name", None)
                kwargs["disable"] = False
                import io
                kwargs.setdefault("file", io.StringIO())
                super().__init__(*args, **kwargs)

            def update(self, n=1):
                if self.disable:
                    self.n = getattr(self, "n", 0) + n
                else:
                    super().update(n)
                if progress_callback and self.total and self.total > 0 and getattr(self, "unit", "") == "B":
                    percent = (self.n / self.total) * 100.0
                    progress_callback(percent, self.n, self.total)

            def close(self):
                super().close()

        try:
            if self.logger:
                self.logger.info(f"WhisperEngine: Starting model download for {self.model_size} to {model_path}...")

            from huggingface_hub import snapshot_download
            snapshot_download(
                repo_id=repo_id,
                local_dir=model_path,
                tqdm_class=ProgressTqdm,
            )

            if self.logger:
                self.logger.info("WhisperEngine: Model download complete.")

            if progress_callback:
                progress_callback(100.0, 100, 100)
        except Exception as e:
            if self.logger:
                self.logger.error(f"WhisperEngine: Download failed: {e}")
            raise e

    def _is_cuda_usable(self) -> bool:
        try:
            import ctranslate2
            cuda_types = ctranslate2.get_supported_compute_types("cuda")
            return len(cuda_types) > 0
        except Exception:
            return False

    def load_model(self):
        """Loads the Whisper model into memory in a thread-safe manner."""
        with self._load_lock:
            if self.model is not None:
                return

            model_path = self.get_model_path()
            if not self.is_model_downloaded():
                raise FileNotFoundError(f"Whisper model {self.model_size} not found locally. Download it first.")

            if self.logger:
                self.logger.info(f"WhisperEngine: Loading model {self.model_size} from {model_path}...")

            try:
                if self._is_cuda_usable():
                    if self.logger:
                        self.logger.info("WhisperEngine: CUDA available, loading with GPU acceleration.")
                    self.model = WhisperModel(model_path, device="cuda", compute_type="float16")
                else:
                    if self.logger:
                        self.logger.info("WhisperEngine: CUDA not available, loading with CPU/int8.")
                    self.model = WhisperModel(model_path, device="cpu", compute_type="int8")

                if self.logger:
                    self.logger.info("WhisperEngine: Model successfully loaded into memory.")
            except Exception as e:
                if self.logger:
                    self.logger.warning(f"WhisperEngine: Failed loading model: {e}. Retrying with CPU/int8.")
                try:
                    self.model = WhisperModel(model_path, device="cpu", compute_type="int8")
                    if self.logger:
                        self.logger.info("WhisperEngine: Model loaded with CPU/int8 fallback.")
                except Exception as e2:
                    if self.logger:
                        self.logger.error(f"WhisperEngine: Critical error loading model: {e2}")
                    raise e2

    def transcribe(self, audio_filepath: str) -> str:
        """
        Synchronously transcribes the given WAV file.
        Should be called inside a worker thread.
        """
        if self.model is None:
            self.load_model()

        if not audio_filepath or not os.path.exists(audio_filepath):
            return ""

        if self.logger:
            self.logger.info(f"WhisperEngine: Transcribing {audio_filepath} (Language: {self.language})...")

        try:
            segments, info = self.model.transcribe(
                audio_filepath,
                language=self.language,
                beam_size=1,
                vad_filter=True
            )

            text_segments = []
            for segment in segments:
                text_segments.append(segment.text)

            transcribed_text = "".join(text_segments).strip()

            if self.logger:
                self.logger.info(f"WhisperEngine: Transcription complete. Text: '{transcribed_text}'")

            return transcribed_text
        except RuntimeError as e:
            if "cublas" in str(e).lower() or "cuda" in str(e).lower():
                if self.logger:
                    self.logger.warning(f"WhisperEngine: CUDA runtime error: {e}. Reloading model on CPU...")
                with self._load_lock:
                    model_path = self.get_model_path()
                    self.model = WhisperModel(model_path, device="cpu", compute_type="int8")
                return self.transcribe(audio_filepath)
            raise e
        except Exception as e:
            if self.logger:
                self.logger.error(f"WhisperEngine: Transcription failed: {e}\n{traceback.format_exc()}")
            raise e

    def transcribe_async(self, audio_filepath: str, on_success_callback, on_error_callback):
        """Runs transcription in a background thread to prevent UI lockups."""
        def _run():
            try:
                text = self.transcribe(audio_filepath)
                # Cleanup temp WAV file after transcription
                try:
                    if os.path.exists(audio_filepath):
                        os.remove(audio_filepath)
                except Exception:
                    pass
                on_success_callback(text)
            except Exception as e:
                on_error_callback(e)
                
        threading.Thread(target=_run, daemon=True).start()

    def update_config(self, new_config):
        """Updates configurations like language and model size dynamically."""
        self.language = new_config.get("language", "pt")
        new_model_size = new_config.get("model", "small")
        if new_model_size != self.model_size:
            self.model_size = new_model_size
            with self._load_lock:
                self.model = None  # Force reload on next transcription
