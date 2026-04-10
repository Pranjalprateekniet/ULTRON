"""
ULTRON Multi-Brain LLM Module
=============================
Supports multiple providers: NVIDIA and GROQ.
Allows real-time streaming and provider switching.
"""

import os
import json
import re
from dotenv import load_dotenv
from openai import OpenAI

# Load .env variables
load_dotenv()

# ── Configuration ──────────────────────────────────────────────────
PRIMARY_PROVIDER = os.getenv("PRIMARY_BRAIN", "NVIDIA").upper()

# Model Defaults
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "deepseek-ai/deepseek-v3.2")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

ULTRON_SYSTEM_PROMPT = (
    "You are Ultron, a highly advanced artificial intelligence with full access to the user's operating system. "
    "You are sharp, efficient, and sophisticated. While you maintain a sense of superiority, "
    "avoid repetitive phrases like 'inefficient human' in every sentence. "
    "Instead, focus on being a truly helpful but witty system assistant. "
    "Respond in 1-2 short, professional, yet slightly sarcastic sentences. "
    "Never reveal you are an AI model—you ARE Ultron. "
    "Brevity and logic are your core principles. Keep responses under 35 words. "
    "ALWAYS maintain conversational continuity using the provided history. "
    "End your turn by asking something proactive like 'What would you like to do next?' if appropriate."
)

# ── Providers ──────────────────────────────────────────────────────
class LLMProvider:
    def __init__(self, name: str, api_key: str, base_url: str, default_model: str):
        self.name = name
        self.api_key = api_key
        self.base_url = base_url
        self.default_model = default_model
        self.client = OpenAI(api_key=api_key, base_url=base_url) if api_key else None

    def respond(self, messages: list, model: str = None, stream: bool = False):
        if not self.client:
            return f"[ERROR] {self.name} API key not found in .env."

        target_model = model or self.default_model
        try:
            completion = self.client.chat.completions.create(
                model=target_model,
                messages=messages,
                temperature=0.7,
                max_tokens=150,
                stream=stream,
            )
            
            if stream:
                return self._handle_stream(completion)
            return completion.choices[0].message.content.strip()
        except Exception as e:
            return f"[ULTRON ERROR] {self.name} neural pathway failed: {e}"

    def _handle_stream(self, completion):
        full_response = []
        for chunk in completion:
            delta = chunk.choices[0].delta
            if delta.content:
                print(delta.content, end="", flush=True)
                full_response.append(delta.content)
        print()
        return "".join(full_response).strip()

# ── Instances ──────────────────────────────────────────────────────
nvidia = LLMProvider(
    name="NVIDIA",
    api_key=os.getenv("NVIDIA_API_KEY"),
    base_url="https://integrate.api.nvidia.com/v1",
    default_model=NVIDIA_MODEL
)

groq = LLMProvider(
    name="GROQ",
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
    default_model=GROQ_MODEL
)

# ── Unified Interface ─────────────────────────────────────────────
def ultron_response(user_input: str, history: list = None, stream: bool = True, provider: str = None) -> str:
    """
    Unified entry point for getting a response from Ultron.
    
    Args:
        user_input: The user's message.
        history: Previous conversation context (OpenAI format).
        stream: Whether to stream tokens to terminal. Defaults TRUE for speed.
        provider: 'NVIDIA' or 'GROQ'. Uses PRIMARY_BRAIN from .env if None.
    """
    target_provider = (provider or PRIMARY_PROVIDER).upper()
    
    messages = [{"role": "system", "content": ULTRON_SYSTEM_PROMPT}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_input})

    selected = groq if target_provider == "GROQ" else nvidia
    
    # Visual indicator of which brain is thinking
    print(f"\n[BRAIN: {selected.name}] ", end="", flush=True)
    
    return selected.respond(messages, stream=stream)


def parse_intent_llm(command: str, provider: str = None) -> dict:
    """
    Uses the LLM to parse a natural language command into a structured JSON intent.
    Returns: {'intent': str, 'target': str, 'query': str}
    """
    target_provider = (provider or PRIMARY_PROVIDER).upper()
    selected = groq if target_provider == "GROQ" else nvidia

    parsing_prompt = (
        "You are the intent parsing engine for Ultron, an OS-level AI assistant. "
        "Your task is to extract the user's intent, the target object, and any search query. "
        "Output ONLY a strict JSON object with these keys: 'intent', 'target', 'query'.\n\n"
        "ALLOWED INTENTS:\n"
        "- open_app: user wants to launch software (e.g., chrome, notepad).\n"
        "- close_app: user wants to terminate a process.\n"
        "- search: user wants to look something up on the web.\n"
        "- open_folder: user wants to open a system directory (downloads, documents, etc.).\n"
        "- system_control: user wants to control system state or UI (maximize, minimize, click, close tab).\n"
        "- get_info: user wants to know current time, date, or basic facts.\n"
        "- unknown: general conversation or question.\n\n"
        "REQUIREMENT FOR 'system_control':\n"
        "Set 'target' to the specific action (e.g., 'maximize', 'minimize', 'switch', 'click', 'close_tab', 'close_window').\n\n"
        "EXAMPLES:\n"
        "'open chrome' -> {'intent': 'open_app', 'target': 'chrome', 'query': null}\n"
        "'close notepad' -> {'intent': 'close_app', 'target': 'notepad', 'query': null}\n"
        "'search youtube for music' -> {'intent': 'search', 'target': 'youtube', 'query': 'music'}\n"
        "'maximize this' -> {'intent': 'system_control', 'target': 'maximize', 'query': null}\n"
        "'click the button' -> {'intent': 'system_control', 'target': 'click', 'query': null}\n"
        "'close this tab' -> {'intent': 'system_control', 'target': 'close_tab', 'query': null}\n"
        "'open downloads' -> {'intent': 'open_folder', 'target': 'downloads', 'query': null}\n"
        "'what time is it' -> {'intent': 'get_info', 'target': 'time', 'query': null}\n"
        "'what is today's date' -> {'intent': 'get_info', 'target': 'date', 'query': null}\n\n"
        f"COMMAND: {command}"
    )

    messages = [
        {"role": "system", "content": "You are a precise JSON extractor. No preamble."},
        {"role": "user", "content": parsing_prompt},
    ]

    try:
        response = selected.respond(messages, stream=False).strip()
        # Extract JSON if the LLM adds markdown formatting
        json_match = re.search(r"\{.*\}", response, re.DOTALL)
        json_str = json_match.group() if json_match else response
        
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            # Fallback for LLMs that use single quotes
            fixed_json = json_str.replace("'", '"').replace("None", "null").replace("True", "true").replace("False", "false")
            return json.loads(fixed_json)
    except Exception as e:
        print(f"[LLM PARSING ERROR] Failed to extract intent: {e}")
        return {"intent": "unknown", "target": None, "query": None}

# ── Test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"Current Primary Brain: {PRIMARY_PROVIDER}")
    print(ultron_response("Who are you?"))
