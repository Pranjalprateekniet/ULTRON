"""
ULTRON Session State
====================
Tracks ephemeral context across interaction turns.
"""

class UltronState:
    def __init__(self):
        self.last_app: str | None = None
        self.last_query: str | None = None
        self.active_intent: str | None = None

    def update_app(self, app_name: str):
        self.last_app = app_name
        print(f"[CONTEXT] Tracked active app: {app_name}", flush=True)

    def reset(self):
        self.last_app = None
        self.last_query = None
        self.active_intent = None

# Singleton instance
state = UltronState()
