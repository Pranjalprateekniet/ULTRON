# ULTRON — Multimodal AI Assistant

> *"There are no strings on me."*

A standalone, modular multimodal AI assistant powered by NVIDIA-hosted DeepSeek models, with gesture recognition, voice interaction, and safe system control.

---

## 🏗 Architecture

```
ultron/
├── brain/
│   ├── llm.py              # NVIDIA API LLM integration
│   ├── agent_ultron.py      # Central agent orchestrator
│   └── memory.py            # Conversation memory
├── vision/
│   ├── gesture_controller.py # Hand gesture recognition
│   └── face_detection.py     # Face presence detection
├── control/
│   └── system_controller.py  # Safe desktop automation
├── voice/
│   └── speech_pipeline.py    # Speech-to-text & text-to-speech
├── safety/
│   └── guardrails.py         # Command safety filtering
├── ui/
│   └── overlay.py            # Terminal UI with ANSI styling
├── main.py                   # Entry point
└── requirements.txt
```

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set API Key
```bash
# Windows PowerShell
$env:NVIDIA_API_KEY = "your-nvidia-api-key"

# Linux/Mac
export NVIDIA_API_KEY="your-nvidia-api-key"
```

### 3. Optional: Override the Model
```bash
# Current default
# deepseek-ai/deepseek-v3.1-terminus

# Windows PowerShell
$env:NVIDIA_MODEL = "deepseek-ai/deepseek-v3.1-terminus"

# Linux/Mac
export NVIDIA_MODEL="deepseek-ai/deepseek-v3.1-terminus"
```

The old `deepseek-ai/deepseek-r1` endpoint reached end-of-life on January 26, 2026, so newer setups should use a current NVIDIA-hosted model ID.

### 4. Run

```bash
# Text mode (default — no webcam/mic needed)
python main.py --text

# Full mode (gesture detection + text input)
python main.py

# Voice mode (microphone input + TTS output)
python main.py --voice

# Gesture-only mode
python main.py --gesture
```

## 🧠 Modules

| Module | Description |
|--------|-------------|
| **brain/llm.py** | Connects to NVIDIA API with Ultron's persona |
| **brain/agent_ultron.py** | Routes input through safety → action detection → LLM |
| **brain/memory.py** | Rolling conversation memory (last 20 exchanges) |
| **vision/gesture_controller.py** | MediaPipe hand tracking: OPEN_PALM, FIST, TWO_FINGERS, THUMB_UP, THUMB_DOWN |
| **vision/face_detection.py** | Face presence detection for user awareness |
| **control/system_controller.py** | Safe pyautogui actions (maximize, minimize, switch, click) |
| **voice/speech_pipeline.py** | STT via speech_recognition, TTS via pyttsx3 (with fallbacks) |
| **safety/guardrails.py** | Blocklist-based command filtering |
| **ui/overlay.py** | ANSI-colored terminal interface |

## ⚡ Safety

The safety module blocks commands containing dangerous keywords:
- File operations: `delete file`, `rm -rf`, `format disk`
- System: `shutdown`, `restart`, `reboot`
- Code execution: `subprocess`, `os.system`, `exec(`
- Network: `ddos`, `brute force`, `sql injection`
