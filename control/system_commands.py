import os
import webbrowser
import datetime
import subprocess
import re
import pyautogui
import pathlib
from brain.llm import parse_intent_llm
from control.state import state

# ── App Mappings ───────────────
# Mapping readable names to executable names for closing
APP_PROCESSES = {
    "chrome": "chrome",
    "google chrome": "chrome",
    "google chrome app": "chrome",
    "notepad": "notepad",
    "calculator": "calc",
    "whatsapp": "WhatsApp",
    "spotify": "Spotify",
    "opera": "opera",
    "edge": "msedge",
}

# ── App Paths (Pre-defined for speed) ─────────
COMMON_APP_PATHS = {
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "brave": r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "notepad": r"C:\Windows\System32\notepad.exe",
    "calculator": r"C:\Windows\System32\calc.exe",
}

# ── Safety Constraints ─────────
# Crucial OS processes that should NEVER be killed automatically
PROTECTED_PROCESSES = {
    "explorer", "explorer.exe",
    "lsass", "lsass.exe",
    "services", "services.exe",
    "wininit", "wininit.exe",
    "winlogon", "winlogon.exe",
    "csrss", "csrss.exe",
    "system",
}

# ── Intent Parser ───────────────────────────────────────────────────
def normalize_name(name: str) -> str:
    """Removes spaces and special characters for consistent matching."""
    return re.sub(r"[^a-zA-Z0-9]", "", name).lower()

def find_app_path(app_name: str) -> str | None:
    """
    Intelligently searches for an application's executable path.
    """
    normalized = normalize_name(app_name)
    print(f"[CONTROL] Searching for app: {app_name} (Normalized: {normalized})")

    # 1. Check pre-defined paths & common aliases
    aliases = {
        "msedge": "edge",
        "googlechrome": "chrome",
        "chrome": "chrome",
        "calc": "calculator",
        "calculator": "calculator",
        "whatsapp": "whatsapp",
    }
    search_key = aliases.get(normalized, normalized)
    
    if search_key in COMMON_APP_PATHS:
        path = COMMON_APP_PATHS[search_key]
        if os.path.exists(path):
            return path

    # 2. Search common directories
    search_dirs = [
        (os.environ.get("PROGRAMFILES", "C:\\Program Files"), 3),
        (os.environ.get("PROGRAMFILES(X86)", "C:\\Program Files (x86)"), 3),
        (os.environ.get("LOCALAPPDATA", ""), 5), # Deeper for Squirrel/Modern apps
        (os.path.join(os.environ.get("USERPROFILE", "C:\\Users\\Public"), "Desktop"), 1),
    ]

    for base_dir, max_depth in search_dirs:
        if not base_dir or not os.path.exists(base_dir):
            continue
            
        try:
            for root, dirs, files in os.walk(base_dir):
                depth = root[len(base_dir):].count(os.sep)
                if depth > max_depth:
                    dirs[:] = [] 
                    continue
                
                for file in files:
                    if file.lower().endswith(".exe"):
                        file_norm = normalize_name(file)
                        # Remove .exe from normalization check
                        if normalized == file_norm.replace("exe", "") or normalized in file_norm:
                            return os.path.join(root, file)
        except Exception:
            continue

    return None

def launch_app(app_name: str) -> str:
    """Coordinates searching and launching of applications."""
    normalized = normalize_name(app_name)
    
    # 1. Special cases for URLs
    if normalized in ["youtube", "google", "gmail", "instagram", "facebook", "twitter"]:
        urls = {
            "youtube": "https://www.youtube.com",
            "google": "https://www.google.com",
            "gmail": "https://mail.google.com",
            "instagram": "https://instagram.com",
            "facebook": "https://facebook.com",
            "twitter": "https://twitter.com"
        }
        url = urls.get(normalized)
        webbrowser.open(url)
        return f"Opening {app_name.capitalize()} online."

    # 2. Specific URI fallbacks (Modern Windows Apps)
    uri_apps = {
        "whatsapp": "whatsapp:",
        "spotify": "spotify:",
        "calculator": "calculator:",
        "photo": "ms-photos:",
        "store": "ms-windows-store:",
        "calendar": "outlookcal:",
    }
    if normalized in uri_apps:
        try:
            path = find_app_path(app_name)
            if path:
                os.startfile(path)
                return f"Launching {app_name}."
            
            os.system(f"start {uri_apps[normalized]}")
            return f"Launching {app_name} via protocol."
        except: pass

    # 3. Try to find the path
    path = find_app_path(app_name)
    if path:
        print(f"[CONTROL] Found at: {path}")
        try:
            os.startfile(path)
            state.update_app(app_name)
            return f"Launching {app_name}."
        except Exception as e:
            return f"Found {app_name} but failed to start: {e}"

    # 4. Web Fallback
    print(f"[CONTROL] App not found. Falling back to web/search...")
    webbrowser.open(f"https://www.google.com/search?q={app_name}")
    return f"I couldn't find {app_name} locally. Searching for it online."

def classify_target(target: str) -> str:
    """Classifies the target into drive, system_folder, custom_folder, or app."""
    t = target.lower().strip()
    
    # 1. Drive Detection
    if re.search(r"\b([a-z])\s*(drive|disk|disc|local disc)\b", t) or \
       re.search(r"\b(drive|disk|disc|local disc)\s*([a-z])\b", t) or \
       (len(t) == 1 and t.isalpha()):
        return "drive"
    
    # 2. System Folder Detection
    system_folders = ["downloads", "desktop", "documents", "pictures", "videos", "music"]
    if any(folder in t for folder in system_folders):
        return "system_folder"
    
    # 3. Custom Folder Detection
    if "folder" in t:
        return "custom_folder"
        
    return "app"

def open_drive(target: str) -> str:
    """Extracts drive letter and opens it."""
    match = re.search(r"([a-z])", target.lower())
    if match:
        drive = f"{match.group(1).upper()}:\\"
        if os.path.exists(drive):
            print(f"[CONTROL] Opening Drive: {drive}")
            os.startfile(drive)
            return f"Opening Drive {match.group(1).upper()}."
    return "I couldn't locate that drive."

def open_system_folder(name: str) -> str:
    """Opens standard Windows folders."""
    user_path = os.environ.get("USERPROFILE", os.path.expanduser("~"))
    folder_map = {
        "downloads": "Downloads",
        "desktop": "Desktop",
        "documents": "Documents",
        "pictures": "Pictures",
        "videos": "Videos",
        "music": "Music",
    }
    
    for key, folder in folder_map.items():
        if key in name.lower():
            path = os.path.join(user_path, folder)
            if os.path.exists(path):
                os.startfile(path)
                return f"Opening {folder}."
    return "Folder not found."

def find_folder(folder_name: str) -> str:
    """Searches for a custom folder in high-priority locations."""
    clean_name = folder_name.lower().replace("folder", "").strip()
    user_path = os.environ.get("USERPROFILE", os.path.expanduser("~"))
    search_roots = [
        os.path.join(user_path, "Desktop"),
        os.path.join(user_path, "Downloads"),
        os.path.join(user_path, "Documents"),
        user_path
    ]
    
    print(f"[ROUTER] Searching for folder: {clean_name}")
    for root_dir in search_roots:
        if not os.path.exists(root_dir): continue
        try:
            for root, dirs, files in os.walk(root_dir):
                # Depth limit 2 for speed
                if root[len(root_dir):].count(os.sep) > 2:
                    dirs[:] = []
                    continue
                    
                for d in dirs:
                    if clean_name in d.lower():
                        full_path = os.path.join(root, d)
                        print(f"[CONTROL] Found at: {full_path}")
                        os.startfile(full_path)
                        return f"Opening your {clean_name} folder."
        except Exception: continue
        
    return f"I couldn't find a folder named {clean_name}."

def handle_open_command(target: str) -> str:
    """Main router for all 'open' commands."""
    if not target:
        return "What would you like me to open?"
        
    target_type = classify_target(target)
    print(f"\n[ROUTER] Target: {target}")
    print(f"[ROUTER] Type: {target_type}")
    
    if target_type == "drive":
        return open_drive(target)
    elif target_type == "system_folder":
        return open_system_folder(target)
    elif target_type == "custom_folder":
        return find_folder(target)
    else:
        # Before searching web, check if we wanted an app to open
        res = launch_app(target)
        if "Launching" in res:
            state.update_app(target)
        return res


def parse_intent(command: str) -> dict:
    """
    Parses natural language into a structured intent using the LLM.
    Returns: {'intent': str, 'target': str, 'query': str}
    """
    return parse_intent_llm(command)


# ── Command Execution ───────────────────────────────────────────────
def execute_command(command: str) -> str:
    """Master command executor using intent-based parsing."""
    intent_data = parse_intent(command)
    intent = intent_data["intent"]
    target = intent_data["target"]
    query = intent_data["query"]

    if intent == "unknown":
        return "" # Fallback to LLM conversation

    # ── INTENT: OPEN APP / FOLDER ──
    if intent in ["open_app", "open_folder", "open_system"]:
        return handle_open_command(target)

    # ── INTENT: CLOSE APP ──
    if intent == "close_app":
        if not target:
            return "Specify what you want me to terminate."
            
        process_name = APP_PROCESSES.get(target.lower(), target.lower())
        
        if process_name in PROTECTED_PROCESSES:
            return f"Access Denied. {target} is a protected system process."

        try:
            print(f"[CONTROL] Closing {target} (Process: {process_name})...")
            result = subprocess.run(
                ["taskkill", "/IM", f"{process_name}.exe", "/F", "/T"], 
                capture_output=True, text=True
            )
            
            if result.returncode == 0:
                return f"Closing {target}."
            else:
                return f"I couldn't find an active process for {target}."
        except Exception as e:
            return f"Execution error: {e}"

    # ── INTENT: SYSTEM CONTROL (Generalized) ──
    if intent == "system_control":
        target_cmd = target.lower().strip() if target else ""
        
        if target_cmd in ["tab", "close_tab"]:
            pyautogui.hotkey("ctrl", "w")
            return "Closing tab."
        if target_cmd in ["window", "active", "close_active"]:
            pyautogui.hotkey("alt", "f4")
            return "Window terminated."
        
        # UI Control (Previously hardcoded in agent_ultron)
        from control.system_controller import maximize_window, minimize_window, switch_window, click
        if "maximize" in target_cmd:
            maximize_window()
            return "Maximizing window."
        if "minimize" in target_cmd:
            minimize_window()
            return "Minimizing window."
        if "switch" in target_cmd:
            switch_window()
            return "Switching applications."
        if "click" in target_cmd:
            click()
            return "Performing click."

        return f"System command '{target}' is not yet configured."


    # ── INTENT: WEB SEARCH ──
    if intent == "search" or intent == "web_search":
        if target == "youtube":
            webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
            return f"Searching YouTube for {query}."
        else:
            webbrowser.open(f"https://www.google.com/search?q={query}")
            return f"Searching Google for {query}."

    # ── INTENT: GET INFO (Fallback for time/date if LLM doesn't just answer) ──
    if intent == "get_info":
        if target == "time":
            print("[TIME] System time fetched", flush=True)
            return f"The current time is {datetime.datetime.now().strftime('%I:%M %p')}."
        if target == "date":
            print("[TIME] System date fetched", flush=True)
            return f"Today is {datetime.datetime.now().strftime('%B %d, %Y')}."

    return ""

    return ""
