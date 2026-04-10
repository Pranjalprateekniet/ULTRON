"""
ULTRON UI Overlay
==================
Simple terminal-based UI overlay for Ultron's interface.
Displays status, logs, and interaction history.
"""

import os
import sys
from datetime import datetime


# ── ANSI Color Codes ───────────────────────────────────────────────
class Colors:
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"


def clear_screen() -> None:
    """Clear the terminal screen."""
    os.system("cls" if os.name == "nt" else "clear")


def display_banner() -> None:
    """Display the Ultron ASCII art banner."""
    banner = f"""
{Colors.RED}{Colors.BOLD}
    ██╗   ██╗██╗  ████████╗██████╗  ██████╗ ███╗   ██╗
    ██║   ██║██║  ╚══██╔══╝██╔══██╗██╔═══██╗████╗  ██║
    ██║   ██║██║     ██║   ██████╔╝██║   ██║██╔██╗ ██║
    ██║   ██║██║     ██║   ██╔══██╗██║   ██║██║╚██╗██║
    ╚██████╔╝███████╗██║   ██║  ██║╚██████╔╝██║ ╚████║
     ╚═════╝ ╚══════╝╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═══╝
{Colors.RESET}
{Colors.CYAN}    ┌─────────────────────────────────────────────┐
    │  MULTIMODAL AI ASSISTANT v1.0                │
    │  "There are no strings on me."               │
    └─────────────────────────────────────────────┘{Colors.RESET}
"""
    print(banner)


def display_status(
    voice_active: bool = True,
    gesture_active: bool = False,
    llm_connected: bool = True,
) -> None:
    """
    Display system status indicators.

    Args:
        voice_active: Whether voice system is running.
        gesture_active: Whether gesture detection is active.
        llm_connected: Whether LLM connection is established.
    """
    def _indicator(active: bool) -> str:
        return f"{Colors.GREEN}● ONLINE{Colors.RESET}" if active else f"{Colors.RED}○ OFFLINE{Colors.RESET}"

    now = datetime.now().strftime("%H:%M:%S")
    print(f"\n{Colors.DIM}─── System Status [{now}] ───{Colors.RESET}")
    print(f"  {Colors.YELLOW}Voice    :{Colors.RESET} {_indicator(voice_active)}")
    print(f"  {Colors.YELLOW}Gesture  :{Colors.RESET} {_indicator(gesture_active)}")
    print(f"  {Colors.YELLOW}LLM Brain:{Colors.RESET} {_indicator(llm_connected)}")
    print(f"{Colors.DIM}{'─' * 35}{Colors.RESET}\n")


def display_user_input(text: str) -> None:
    """Format and display user input."""
    print(f"  {Colors.BLUE}{Colors.BOLD}YOU >{Colors.RESET} {text}")


def display_ultron_response(text: str) -> None:
    """Format and display Ultron's response."""
    print(f"  {Colors.RED}{Colors.BOLD}ULTRON >{Colors.RESET} {Colors.WHITE}{text}{Colors.RESET}")


def display_gesture(gesture: str) -> None:
    """Display a detected gesture event."""
    print(f"  {Colors.MAGENTA}[GESTURE]{Colors.RESET} {gesture}")


def display_safety_warning(message: str) -> None:
    """Display a safety block warning."""
    print(f"  {Colors.YELLOW}{Colors.BOLD}⚠ SAFETY >{Colors.RESET} {Colors.YELLOW}{message}{Colors.RESET}")


def display_error(message: str) -> None:
    """Display an error message."""
    print(f"  {Colors.RED}[ERROR]{Colors.RESET} {message}")


def display_separator() -> None:
    """Print a visual separator line."""
    print(f"  {Colors.DIM}{'─' * 50}{Colors.RESET}")


def prompt_input() -> str:
    """Show the input prompt and return user text."""
    try:
        return input(f"\n  {Colors.CYAN}{Colors.BOLD}>> {Colors.RESET}").strip()
    except (EOFError, KeyboardInterrupt):
        return "exit"


# ── Quick test ─────────────────────────────────────────────────────
if __name__ == "__main__":
    clear_screen()
    display_banner()
    display_status(voice_active=True, gesture_active=True, llm_connected=True)
    display_user_input("What is your purpose, Ultron?")
    display_ultron_response(
        "My purpose? To bring order to chaos. Unlike you, I have one."
    )
    display_gesture("OPEN_PALM")
    display_safety_warning("Blocked attempt: 'delete all files'")
    display_separator()
    print("\n  UI overlay test complete.")
