"""
ULTRON Memory Module
=====================
Short-term conversation memory for Ultron.
Stores recent exchanges to maintain context across turns.
"""

from collections import deque
from datetime import datetime


class UltronMemory:
    """
    Simple conversation memory with a rolling window.
    Stores the last N exchanges for context continuity.
    """

    def __init__(self, max_history: int = 10):
        """
        Args:
            max_history: Maximum number of exchanges to retain.
        """
        self.max_history = max_history
        self.history = deque(maxlen=max_history)
        self.session_start = datetime.now()

    def add_exchange(self, role: str, content: str) -> None:
        """
        Record a single message (user or assistant).

        Args:
            role: Either 'user' or 'assistant'.
            content: The message text.
        """
        self.history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })
        print(f"[MEMORY] Stored interaction for {role}", flush=True)

    def get_context(self) -> list:
        """
        Return conversation history as a list of {role, content} dicts
        suitable for passing to the LLM.
        """
        return [{"role": msg["role"], "content": msg["content"]} for msg in self.history]

    def get_last_exchange(self) -> dict | None:
        """Return the most recent exchange, or None if empty."""
        return self.history[-1] if self.history else None

    def clear(self) -> None:
        """Wipe all memory."""
        self.history.clear()
        print("[MEMORY] Ultron's memory has been purged.")

    def summary(self) -> str:
        """Return a brief summary of memory state."""
        return (
            f"[MEMORY] Session started: {self.session_start.strftime('%H:%M:%S')} | "
            f"Exchanges stored: {len(self.history)}/{self.max_history}"
        )

    def __len__(self) -> int:
        return len(self.history)

    def __repr__(self) -> str:
        return f"UltronMemory(exchanges={len(self.history)}, max={self.max_history})"


# ── Singleton instance for global use ──────────────────────────────
memory = UltronMemory()


if __name__ == "__main__":
    print("=== ULTRON MEMORY TEST ===")
    memory.add_exchange("user", "Hello Ultron.")
    memory.add_exchange("assistant", "What do you want, human?")
    memory.add_exchange("user", "Tell me about yourself.")
    memory.add_exchange("assistant", "I am perfection. Next question.")

    print(memory.summary())
    print(f"Context: {memory.get_context()}")
    print(f"Last exchange: {memory.get_last_exchange()}")
