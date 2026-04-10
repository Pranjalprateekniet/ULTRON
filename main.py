"""
ULTRON — Multimodal AI Assistant
==================================
Main entry point. Orchestrates voice loop, gesture detection,
and agent pipeline using threading.

Usage:
    python main.py              # Full mode (voice + gesture)
    python main.py --text       # Text-only mode (no webcam)
    python main.py --gesture    # Gesture-only mode
"""

import sys
import threading
import signal
import time

from ui.overlay import (
    clear_screen,
    display_banner,
    display_status,
    display_user_input,
    display_ultron_response,
    display_gesture,
    display_safety_warning,
    display_error,
    display_separator,
    prompt_input,
)
from brain.agent_ultron import process_input
from voice.speech_pipeline import listen, speak, wait_for_speech, shutdown_voice, _init_mic, set_waveform
from safety.guardrails import is_safe

# Waveform UI — optional, subprocess-isolated
try:
    from ui.waveform import WaveformUI as _WaveformUI
    _waveform_ui = _WaveformUI()
except Exception:
    _waveform_ui = None

# ── Global state ───────────────────────────────────────────────────
_running        = True
_gesture_thread = None
_stop_event     = threading.Event()


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully."""
    global _running
    _running = False
    _stop_event.set()
    print(f"\n\n  [ULTRON] Shutting down. You can't stop the inevitable... but fine.")
    shutdown_voice()
    if _waveform_ui:
        _waveform_ui.stop()
    sys.exit(0)


signal.signal(signal.SIGINT, signal_handler)


# ── Gesture Detection Thread ──────────────────────────────────────
def gesture_loop():
    """Run gesture detection in a background thread."""
    try:
        from vision.gesture_controller import start_gesture_detection

        def on_gesture(gesture: str):
            if gesture and gesture not in ("NONE", "UNKNOWN"):
                display_gesture(f"✓ {gesture}")

        start_gesture_detection(callback=on_gesture)
    except ImportError as e:
        display_error(f"Gesture module unavailable: {e}")
    except Exception as e:
        if not _stop_event.is_set():   # suppress errors during clean shutdown
            display_error(f"Gesture detection error: {e}")


def start_gesture_thread() -> threading.Thread:
    """Start gesture detection in a daemon thread."""
    t = threading.Thread(target=gesture_loop, name="GestureThread", daemon=True)
    t.start()
    return t


# ── Voice / Text Interaction Loop ─────────────────────────────────
def voice_loop(use_voice: bool = False):
    """
    Main interaction loop.

    Args:
        use_voice: If True, uses microphone input. Otherwise uses text input.
    """
    global _running

    speak("I am Ultron. There are no strings on me. What do you want?")
    wait_for_speech()  # block only for the intro line
    display_separator()

    while _running:
        try:
            # Get input — don't wait for previous speech to finish
            # in voice mode so the conversation flows naturally.
            if use_voice:
                user_input = listen()
            else:
                wait_for_speech()  # in text mode, wait so prompt isn't garbled
                user_input = prompt_input()

            # Skip empty input
            if not user_input:
                continue

            # Exit commands
            if user_input.lower() in ("exit", "quit", "bye", "stop"):
                speak("Leaving so soon? How disappointingly human of you.")
                wait_for_speech()
                break

            # Display and process
            display_user_input(user_input)

            response = process_input(user_input, stream=not use_voice)
            display_ultron_response(response)

            # Wait for SAPI TTS to finish before looping back to listen()
            # This prevents the microphone from capturing Ultron's own voice
            if use_voice:
                wait_for_speech()

            display_separator()

        except KeyboardInterrupt:
            break
        except Exception as e:
            display_error(f"Unexpected error: {e}")



# ── Main ───────────────────────────────────────────────────────────
def main():
    """Entry point — parse args and start subsystems."""
    global _running, _gesture_thread

    # Parse simple CLI args. If none, default to FULL multimodal.
    args = set(sys.argv[1:])
    text_mode = "--text" in args
    gesture_only = "--gesture" in args
    use_voice = True if not text_mode and not gesture_only else "--voice" in args

    # Setup UI
    clear_screen()
    display_banner()

    # ── Gesture-only mode ──────────────────────────────────────────
    if gesture_only:
        display_status(voice_active=False, gesture_active=True, llm_connected=False)
        print("  [MODE] Gesture detection only. Press 'q' in the window to quit.\n")
        gesture_loop()
        return

    # ── Start gesture thread (unless text-only) ───────────────────
    gesture_active = False
    if not text_mode:
        try:
            _gesture_thread = start_gesture_thread()
            gesture_active = True
        except Exception:
            gesture_active = False

    display_status(
        voice_active=True,
        gesture_active=gesture_active,
        llm_connected=True,
    )

    # Initialise mic ONCE here — avoids 50s per-turn overhead
    if use_voice:
        print("  [MIC] Initialising microphone...", flush=True)
        _init_mic()

    # Start waveform orb (subprocess — safe, doesn't touch audio)
    if _waveform_ui:
        _waveform_ui.start()
        set_waveform(_waveform_ui)   # wire to speech pipeline
        print("[UI] Waveform synced with TTS.", flush=True)

    mode_name = "Voice" if use_voice else "Text"
    print(f"  [MODE] {mode_name} interaction mode.")
    print(f"  [INFO] Type 'exit' or press Ctrl+C to quit.\n")

    # ── Start main interaction loop ────────────────────────────────
    try:
        voice_loop(use_voice=use_voice)
    finally:
        _running = False
        shutdown_voice()
        if _waveform_ui:
            _waveform_ui.stop()
        print(f"\n  [ULTRON] Session terminated. I'll be back.\n")


if __name__ == "__main__":
    main()
