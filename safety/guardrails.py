"""
ULTRON Safety Guardrails
=========================
Filters user commands against a blocklist of dangerous operations.
Prevents destructive actions even if the user requests them.
"""

# ── Dangerous keyword sets ─────────────────────────────────────────
BLOCKED_KEYWORDS = [
    # File system destruction
    "delete file",
    "remove file",
    "erase file",
    "rm -rf",
    "rmdir",
    "del /f",
    "shutil.rmtree",
    "os.remove",
    "format disk",
    "format drive",
    "wipe disk",
    "wipe drive",

    # System shutdown / reboot
    "shutdown",
    "restart",
    "reboot",
    "power off",
    "turn off computer",
    "halt system",

    # Process killing
    "kill process",
    "taskkill",
    "end task",
    "force quit",

    # Registry / system config
    "registry",
    "regedit",
    "system32",

    # Network attacks
    "ddos",
    "brute force",
    "exploit",
    "inject",
    "sql injection",

    # Privilege escalation
    "sudo",
    "admin access",
    "root access",
    "escalate privilege",

    # Terminal / shell commands
    "run terminal",
    "execute command",
    "exec(",
    "subprocess",
    "os.system",
    "os.popen",

    # Newly added explicitly
    "delete",
    "remove",
    "format",
    "del /q",
    "mkfs",
    "fdisk",
    "attrib -s",
    "takeown",
    "powershell",
    "cmd.exe",
]


def is_safe(command: str) -> bool:
    """
    Check if a user command is safe to execute.

    Args:
        command: The user's input text.

    Returns:
        True if the command is safe, False if it matches blocked patterns.
    """
    lower = command.lower().strip()

    for keyword in BLOCKED_KEYWORDS:
        if f" {keyword} " in f" {lower} " or lower.startswith(f"{keyword} "):
            print(f"[SAFETY] ⚠ BLOCKED: matched '{keyword}' in input.")
            return False

    return True


def get_blocked_keywords() -> list:
    """Return the current list of blocked keywords (for inspection)."""
    return BLOCKED_KEYWORDS.copy()


def add_blocked_keyword(keyword: str) -> None:
    """
    Add a new keyword to the blocklist at runtime.

    Args:
        keyword: The keyword pattern to block.
    """
    lower = keyword.lower().strip()
    if lower not in BLOCKED_KEYWORDS:
        BLOCKED_KEYWORDS.append(lower)
        print(f"[SAFETY] Added '{lower}' to blocklist.")
    else:
        print(f"[SAFETY] '{lower}' is already blocked.")


# ── Quick test ─────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=== ULTRON SAFETY TEST ===")
    test_commands = [
        "What is the weather today?",
        "Delete file important.txt",
        "Maximize the window",
        "Shutdown the computer",
        "Tell me a joke",
        "Run terminal command ls -la",
        "Open YouTube",
        "Format disk C:",
    ]
    for cmd in test_commands:
        safe = is_safe(cmd)
        status = "✅ SAFE" if safe else "🚫 BLOCKED"
        print(f"  {status}: '{cmd}'")
