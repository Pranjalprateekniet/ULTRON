"""
ULTRON Speech Pipeline
======================
- TTS  : Windows SAPI5 via PowerShell subprocess (non-blocking, no device lock)
- STT  : SpeechRecognition with persistent open mic, calibrated once at startup
"""

import re
import subprocess
import threading
import os
import tempfile
import numpy as np
from pydub import AudioSegment
import winsound
import wave


_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODEL_PATH = os.path.join(_BASE_DIR, "models", "en_US-lessac-low.onnx")

try:
    from piper.voice import PiperVoice
    print("  [VOICE] Loading Ultron Speech Core (Piper TTS)...")
    _tts = PiperVoice.load(_MODEL_PATH)
except ImportError:
    print("  [VOICE WARNING] piper-tts not installed. Please run `pip install piper-tts`.")
    _tts = None
except Exception as e:
    print(f"  [VOICE WARNING] Failed to load Piper TTS model: {e}")
    _tts = None

try:
    import speech_recognition as sr
    _recognizer = sr.Recognizer()
    _STT_AVAILABLE = True
except ImportError:
    _STT_AVAILABLE = False

# ── TTS state ─────────────────────────────────────────────────
_speech_lock = threading.Lock()

# ── Waveform hook (set from main.py after waveform.start()) ───
_waveform_ref = None   # will hold a WaveformUI instance if available

def set_waveform(wf) -> None:
    """Called from main.py to wire up the waveform UI."""
    global _waveform_ref
    _waveform_ref = wf

# ── Mic state ─────────────────────────────────────────────────
_mic = None
_audio_source = None
_mic_ready = False

_active_tts_thread = None

# ── AUDIO EFFECTS ─────────────────────────────────────────────
def _apply_cinematic_filters(audio: AudioSegment) -> AudioSegment:
    """
    Applies custom cinematic filters using numpy:
    - Distortion (tanh)
    - Metallic Modulation (LFO)
    - Cinematic Echo (Delay)
    - Pitch reduction (via sampling rate)
    """
    # 1. Slow down for deep voice (Pitch)
    new_frame_rate = int(audio.frame_rate * 0.82)
    audio = audio._spawn(audio.raw_data, overrides={'frame_rate': new_frame_rate})
    audio = audio.set_frame_rate(audio.frame_rate)

    # Convert to numpy array
    samples = np.array(audio.get_array_of_samples()).astype(np.float32)
    fs = audio.frame_rate

    # 2. Add Gain & Distortion (Robotic harshness)
    # We use tanh to saturate the signal
    samples = np.tanh(samples * (2.0 / 32768.0)) * 32768.0

    # 3. Metallic Modulation (Ring Modulator LFO @ 40Hz)
    t = np.linspace(0, len(samples) / fs, len(samples), endpoint=False)
    lfo = np.sin(2 * np.pi * 40.0 * t)
    samples = samples * (0.85 + 0.15 * lfo)

    # 4. Cinematic Echo (50ms slapback)
    delay_sec = 0.05
    delay_samples = int(delay_sec * fs)
    if delay_samples < len(samples):
        echo = np.zeros_like(samples)
        echo[delay_samples:] = samples[:-delay_samples] * 0.35
        samples = samples + echo

    # 5. Normalize
    max_val = np.max(np.abs(samples))
    if max_val > 0:
        samples = (samples / max_val) * 32760.0

    # Convert back to AudioSegment
    samples = samples.astype(np.int16)
    return audio._spawn(samples.tobytes())


def _apply_ultron_personality(text: str) -> str:
    """Adds deliberate pauses and formatting for cinematic delivery."""
    t = text.strip()
    # Replace single dots with ellipsis for Piper to pause slightly
    t = t.replace(". ", "... ")
    if t and not t.endswith("."):
        t += "."
    if not t.endswith("..."):
         t = t.replace(".", "... ")
    
    # Simple personality tweaks
    t = t.replace("I am here", "I am... inevitable")
    t = t.replace("I can help", "I shall... calculate a solution")
    
    return t.strip()


# ── TEXT CLEANING ─────────────────────────────────────────────
def _sanitize_text(text: str) -> str:
    if not isinstance(text, str):
        text = str(text)
    text = text.encode("ascii", "ignore").decode()
    text = re.sub(r"['\"`]", "", text)        # remove quotes (break PS command)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ── SPEAK (Piper TTS + pydub) ───────────────────────────────
def _process_and_play(text: str):
    """Internal daemon thread to process and play audio instantly."""
    try:
        with _speech_lock:
            if not _tts:
                print(f"[VOICE ERROR] TTS engine is not initialized (_tts is None).")
                return
            if not text:
                print(f"[VOICE ERROR] Empty text, nothing to speak.")
                return

            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
            temp_file.close()

            with wave.open(temp_file.name, "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(_tts.config.sample_rate)
                
                print(f"[VOICE DEBUG] Synthesizing text...")
                total_frames = 0
                for chunk in _tts.synthesize(text):
                    audio_bytes = chunk.audio_int16_bytes
                    wav_file.writeframes(audio_bytes)
                    total_frames += len(audio_bytes) // 2
                
                print(f"[VOICE DEBUG] Synthesis complete. Total frames: {total_frames}")
            
            if total_frames == 0:
                print(f"[VOICE ERROR] Piper synthesized 0 frames! Something is wrong with the model or input.")
                return

            # apply cinematic filters
            audio = AudioSegment.from_wav(temp_file.name)
            ultron_audio = _apply_cinematic_filters(audio)
            
            # Export to a temporary wave file for reliable windows playback
            out_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
            out_file.close()
            ultron_audio.export(out_file.name, format="wav")
            
            # Compute RMS for waveform reactivity
            if _waveform_ref:
                try:
                    samples_np = np.frombuffer(ultron_audio.raw_data, dtype=np.int16).astype(np.float32)
                    if len(samples_np) > 0:
                        rms = float(np.sqrt(np.mean(samples_np ** 2)))
                        _waveform_ref.update_amplitude(rms)
                except Exception:
                    pass

            # Play audio (blocking in this thread, non-blocking from speak())
            print(f"[VOICE DEBUG] Audio generated, sending to winsound...")
            winsound.PlaySound(out_file.name, winsound.SND_FILENAME)
            print(f"[VOICE DEBUG] Audio playback completed.")

            # Return waveform to idle breathing after speech ends
            if _waveform_ref:
                _waveform_ref.set_idle()

    except Exception as e:
        print(f"[VOICE ERROR] Failure in _process_and_play: {str(e)}")
    finally:
        try:
            if 'temp_file' in locals() and temp_file and os.path.exists(temp_file.name):
                os.remove(temp_file.name)
        except Exception:
            pass
        try:
            if 'out_file' in locals() and out_file and os.path.exists(out_file.name):
                os.remove(out_file.name)
        except Exception:
            pass

def speak(text: str) -> None:
    """Non-blocking TTS execution with cinematic personality."""
    global _active_tts_thread
    try:
        clean = _sanitize_text(text)
        ultron_text = _apply_ultron_personality(clean)
        
        print(f"[VOICE] Processing cinematic delivery...")
        print(f"[VOICE] Speaking: {ultron_text}")
        
        if not ultron_text:
            return
        
        # Activate waveform before audio starts
        if _waveform_ref:
            _waveform_ref.set_speaking(0.5)  # pre-warm at medium amp

        _active_tts_thread = threading.Thread(target=_process_and_play, args=(ultron_text,), daemon=True)
        _active_tts_thread.start()
    except Exception as e:
        print(f"[VOICE ERROR] Failed to start speak thread: {str(e)}")

def wait_for_speech() -> None:
    """Block until current TTS process finishes."""
    global _active_tts_thread
    if _active_tts_thread is not None and _active_tts_thread.is_alive():
        _active_tts_thread.join()
        _active_tts_thread = None


# ── MIC INIT (called once at startup) ─────────────────────────
def _init_mic() -> None:
    """Prepare microphone and calibrate ambient noise safely."""
    global _mic, _mic_ready
    if not _STT_AVAILABLE:
        return
    try:
        _mic = sr.Microphone()

        _recognizer.dynamic_energy_threshold = True
        _recognizer.pause_threshold = 0.8
        _recognizer.phrase_threshold = 0.3
        _recognizer.non_speaking_duration = 0.5

        print("  [MIC] Calibrating for ambient noise... (1 sec)", flush=True)
        with _mic as source:
            _recognizer.adjust_for_ambient_noise(source, duration=1.0)
        
        print(f"  [MIC] Ready. Energy threshold: {_recognizer.energy_threshold:.0f}", flush=True)
        _mic_ready = True
    except Exception as e:
        print(f"  [MIC ERROR] {e}", flush=True)
        _mic_ready = False


# ── LISTEN ────────────────────────────────────────────────────
def listen() -> str:
    """
    Record next utterance safely, instantiating the stream per-turn
    to prevent USB audio deadlocks or buffer overflows.
    """
    global _mic_ready

    if not _STT_AVAILABLE or not _mic_ready or _mic is None:
        return input("\n[ULTRON] Speak >> ").strip()

    try:
        print("\n[ULTRON] Listening...", end=" ", flush=True)
        with _mic as source:
            audio = _recognizer.listen(
                source,
                timeout=6,           # wait up to 6s for speech to start
                phrase_time_limit=12  # max 12s utterance
            )
        text = _recognizer.recognize_google(audio)
        print(f"YOU > {text}", flush=True)
        return text

    except sr.WaitTimeoutError:
        print("(timeout — listening again)", flush=True)
        return ""
    except sr.UnknownValueError:
        print("(couldn't understand)", flush=True)
        return ""
    except Exception as e:
        print(f"(mic error: {e})", flush=True)
        return ""


# ── SHUTDOWN ──────────────────────────────────────────────────
def shutdown_voice() -> None:
    global _mic
    pass