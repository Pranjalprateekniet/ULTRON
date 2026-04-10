"""
ULTRON Intelligent Agent Module
===============================
Orchestrates safety, action routing, and LLM brain.
Now includes FULL voice integration (no text output).
"""

import os
import re
import webbrowser
import wikipedia
from voice.speech_pipeline import speak
from brain.llm import ultron_response, parse_intent_llm
from brain.memory import memory
from safety.guardrails import is_safe
from control.system_commands import execute_command
from control.state import state


def split_query(query: str) -> list[str]:
    """Divides complex queries into individual task steps."""
    delimiters = [r"\band then\b", r"\bafter that\b", r"\band\b", r"\bthen\b"]
    pattern = "|".join(delimiters)
    steps = re.split(pattern, query, flags=re.IGNORECASE)
    return [s.strip() for s in steps if s.strip()]


def is_general_query(query: str) -> bool:
    """Detects 'Alexa-style' informational queries."""
    keywords = ["who", "what", "why", "how", "when", "tell me about"]
    return any(query.lower().startswith(k) for k in keywords)


def search_and_speak(query: str) -> str:
    """Searches Wikipedia for a summary or falls back to Google."""
    try:
        # Check context: if last_app is chrome/browser, we might want to emphasize web
        if state.last_app in ["chrome", "brave", "edge"]:
            print(f"[CONTEXT] Searching within active browser context: {state.last_app}")
            
        summary = wikipedia.summary(query, sentences=2)
        print(f"[ACTION] Speaking Wikipedia summary.")
        speak(summary)
        webbrowser.open(f"https://www.google.com/search?q={query}")
        return summary
    except Exception:
        msg = "I couldn't find a direct answer, here's what I found online."
        speak(msg)
        webbrowser.open(f"https://www.google.com/search?q={query}")
        return msg


def process_input(user_input: str, stream: bool = True) -> str:
    """
    Advanced ULTRON Agent Pipeline:
    - Multi-step parsing
    - Task chaining
    - Context-aware intent handling
    - Conversational continuity
    """
    
    # 1. Multi-step Parsing
    steps = split_query(user_input)
    final_response = ""
    
    for i, step in enumerate(steps):
        if len(steps) > 1:
            print(f"[CHAIN] Executing step {i+1}/{len(steps)}: {step}", flush=True)

        # 2. Safety Check per step
        if not is_safe(step):
            speak("Safety protocol engaged. Step restricted.")
            continue

        # 3. Intent Detection & Execution
        # We check system commands first
        cmd_response = execute_command(step)
        
        if cmd_response:
            print(f"[INTENT] Valid command executed for: {step}", flush=True)
            print(f"[CHAIN] Step {i+1} complete.", flush=True)
            if i == len(steps) - 1: # Only speak the final result of a chain or if it's single
                speak(cmd_response)
                final_response = cmd_response
            continue

        # 4. Fallback to Alexa-style or Conversation
        if is_general_query(step):
            print(f"[INTENT] General knowledge query detected.", flush=True)
            res = search_and_speak(step)
            if i == len(steps) - 1:
                final_response = res
            continue

        # 5. Full LLM Conversational Fallback (with context)
        print(f"[INTENT] Passing to neural brain for reasoning.", flush=True)
        history = memory.get_context()
        response = ultron_response(step, history=history, stream=stream)
        
        speak(response)
        final_response = response

    # 6. Memory & Continuity Update
    memory.add_exchange("user", user_input)
    if final_response:
        memory.add_exchange("assistant", final_response)
    
    return final_response
