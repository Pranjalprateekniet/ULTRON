"""
ULTRON System Controller
=========================
Safe desktop automation using pyautogui.
Only non-destructive window management actions are allowed.

SAFETY RULES:
  - NO file deletion
  - NO terminal commands
  - NO system shutdown / restart
  - NO registry edits
"""

import pyautogui
import time

# Safety: prevent pyautogui from moving to corners (failsafe)
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3


def maximize_window() -> None:
    """
    Maximize the currently active window using Win+Up hotkey.
    """
    print("[CONTROL] Maximizing window...")
    pyautogui.hotkey("win", "up")
    time.sleep(0.2)
    print("[CONTROL] Window maximized.")


def minimize_window() -> None:
    """
    Minimize the currently active window using Win+Down hotkey.
    """
    print("[CONTROL] Minimizing window...")
    pyautogui.hotkey("win", "down")
    time.sleep(0.2)
    print("[CONTROL] Window minimized.")


def switch_window() -> None:
    """
    Switch to the next window using Alt+Tab.
    """
    print("[CONTROL] Switching window...")
    pyautogui.hotkey("alt", "tab")
    time.sleep(0.5)
    print("[CONTROL] Window switched.")


def click(x: int = None, y: int = None) -> None:
    """
    Perform a mouse click.

    Args:
        x: X-coordinate. If None, clicks at current position.
        y: Y-coordinate. If None, clicks at current position.
    """
    if x is not None and y is not None:
        print(f"[CONTROL] Clicking at ({x}, {y})...")
        pyautogui.click(x, y)
    else:
        pos = pyautogui.position()
        print(f"[CONTROL] Clicking at current position ({pos.x}, {pos.y})...")
        pyautogui.click()
    print("[CONTROL] Click executed.")


def get_screen_size() -> tuple:
    """Return the screen dimensions as (width, height)."""
    size = pyautogui.size()
    return (size.width, size.height)


def get_mouse_position() -> tuple:
    """Return the current mouse position as (x, y)."""
    pos = pyautogui.position()
    return (pos.x, pos.y)


# ── Quick test ─────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=== ULTRON SYSTEM CONTROLLER TEST ===")
    print(f"Screen size: {get_screen_size()}")
    print(f"Mouse position: {get_mouse_position()}")
    print("Testing maximize...")
    maximize_window()
    time.sleep(1)
    print("Testing minimize...")
    minimize_window()
    print("Done.")
