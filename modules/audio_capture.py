import os
import time
import wave
import tempfile
import threading
import sounddevice as sd
import numpy as np

class AudioCapture:
    def __init__(self, config, on_silence_timeout=None, logger=None):
        """
        config: Dict of configurations (silence_threshold, silence_duration)
        on_silence_timeout: Callback triggered when silence is detected for silence_duration
        """
        self.config = config
        self.on_silence_timeout = on_silence_timeout
        self.logger = logger
        
        # Audio capturing configurations
        self.sample_rate = 16000
        self.channels = 1
        self.dtype = 'int16'
        self.chunk_size = 1024
        
        # Recording state
        self.is_recording = False
        self.frames = []
        self.stream = None
        
        # Callback for real-time VU meter (passes current RMS value)
        self.audio_level_callback = None
        
        # Silence detection state
        self.silence_threshold = self.config.get("silence_threshold", 500)
        self.silence_duration = self.config.get("silence_duration", 3.0)
        self._silence_start_time = None
        self._silence_checking_enabled = False

    def start_recording(self, enable_silence_detection=False, audio_level_callback=None):
        """
        Starts the non-blocking background audio capture stream.
        """
        if self.is_recording:
            return
            
        self.is_recording = True
        self.frames = []
        self.audio_level_callback = audio_level_callback
        self._silence_checking_enabled = enable_silence_detection
        self._silence_start_time = None
        
        self.silence_threshold = self.config.get("silence_threshold", 500)
        self.silence_duration = self.config.get("silence_duration", 3.0)
        
        try:
            # We open an InputStream using the sounddevice background callback
            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=self.dtype,
                blocksize=self.chunk_size,
                callback=self._audio_callback
            )
            self.stream.start()
            if self.logger:
                self.logger.info(f"AudioCapture: Recording started via sounddevice (Silence Detection: {enable_silence_detection})")
        except Exception as e:
            if self.logger:
                self.logger.error(f"AudioCapture: Failed to open sounddevice input stream: {e}")
            self.is_recording = False
            raise e

    def stop_recording(self) -> str:
        """
        Stops recording and returns the absolute path to the temporary WAV file.
        Returns None if no audio was captured.
        """
        if not self.is_recording:
            return None
            
        self.is_recording = False
        
        if self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
            self.stream = None
            
        if self.logger:
            self.logger.info(f"AudioCapture: Recording stopped. Captured {len(self.frames)} chunks.")
            
        if not self.frames:
            return None
            
        # Write frames to a temporary WAV file
        try:
            temp_dir = tempfile.gettempdir()
            temp_filepath = os.path.join(temp_dir, f"voicetyper_{int(time.time())}.wav")
            
            # Concatenate all numpy array frames
            audio_data = np.concatenate(self.frames, axis=0)
            
            with wave.open(temp_filepath, "wb") as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)  # 16-bit = 2 bytes
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_data.tobytes())
                
            if self.logger:
                self.logger.info(f"AudioCapture: Saved temp audio to {temp_filepath}")
            return temp_filepath
        except Exception as e:
            if self.logger:
                self.logger.error(f"AudioCapture: Error saving WAV file: {e}")
            return None

    def _audio_callback(self, indata, frames, time_info, status):
        """
        Low-level audio capture callback running in a background C/PortAudio thread.
        """
        if status and self.logger:
            self.logger.warning(f"AudioCapture Status: {status}")
            
        if not self.is_recording:
            return
            
        # Keep a copy of the buffer
        self.frames.append(indata.copy())
        
        # Calculate RMS using NumPy
        # Convert to float64 to prevent squared overflow of int16
        rms = float(np.sqrt(np.mean(indata.astype(np.float64)**2)))
        
        # Trigger VU level callback if registered
        if self.audio_level_callback:
            self.audio_level_callback(rms)
            
        # Silence detection logic
        if self._silence_checking_enabled:
            if rms < self.silence_threshold:
                if self._silence_start_time is None:
                    self._silence_start_time = time.time()
                elif time.time() - self._silence_start_time >= self.silence_duration:
                    if self.logger:
                        self.logger.info("AudioCapture: Silence threshold exceeded. Auto-stopping...")
                    # Auto-stop and trigger callback in a separate thread so as not to block audio thread
                    if self.on_silence_timeout:
                        threading.Thread(target=self.on_silence_timeout, daemon=True).start()
            else:
                self._silence_start_time = None

    def test_microphone_level(self, duration=3.0, callback=None) -> bool:
        """
        A synchronous blocking method used during onboarding to test if a microphone is
        working and sending data. Calls callback(rms) for each chunk.
        Returns True if signal was detected (RMS > 100), False if dead silence/error.
        """
        max_rms = 0.0
        event = threading.Event()
        
        def local_callback(indata, frames, time_info, status):
            nonlocal max_rms
            rms = float(np.sqrt(np.mean(indata.astype(np.float64)**2)))
            max_rms = max(max_rms, rms)
            if callback:
                callback(rms)
                
        try:
            stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=self.dtype,
                blocksize=self.chunk_size,
                callback=local_callback
            )
            with stream:
                # Sleep for duration in 100ms intervals
                start_time = time.time()
                while time.time() - start_time < duration:
                    time.sleep(0.1)
        except Exception as e:
            if self.logger:
                self.logger.error(f"AudioCapture: Microphone test failed: {e}")
            return False
            
        return max_rms > 100.0  # Returns True if mic isn't completely dead or mute

    def terminate(self):
        """Cleans up resources."""
        self.stop_recording()

# Dry run test
if __name__ == "__main__":
    import sys
    capture = AudioCapture({})
    
    print("Testando microfone por 3 segundos com sounddevice...")
    def print_vu(rms):
        bars = int((rms / 5000.0) * 40)
        sys.stdout.write('\rVU: [' + '#' * min(bars, 40) + ' ' * max(0, 40 - bars) + f'] ({int(rms)})')
        sys.stdout.flush()
        
    success = capture.test_microphone_level(3.0, print_vu)
    print(f"\nMicrofone funcionando: {success}")
    
    capture.terminate()
