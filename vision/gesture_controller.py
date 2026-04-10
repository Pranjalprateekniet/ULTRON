"""
ULTRON Gesture Controller v8 -- Real-Time, Low-Lag
===================================================
ASCII-compatible version for Windows environment.

Modes:
  IDLE   -- no hand / unknown pose
  CURSOR -- index only -> exponential-smooth cursor + pinch click
  SWIPE  -- open palm -> velocity-based app switch

Cursor pipeline (in order, no buffers):
  1. Exponential smoothing   (alpha = 0.70)
  2. Velocity cap            (VEL_CAP = 150 px/frame)
  3. Dead zone               (DEAD_ZONE = 2 px)
  4. Constant sensitivity    (SENS = 1.20)
  5. Optional micro-boost    (x 1.20 when movement > 10 px)
  6. Clamp to screen bounds
"""

from __future__ import annotations

import math
import time
from collections import deque

import cv2
import mediapipe as mp
import numpy as np
import pyautogui

# -- Cursor tuning -------------------------------------------------------------
ALPHA       = 0.65   # Balanced smoothing
SENS        = 1.20   # constant sensitivity multiplier
DEAD_ZONE   = 3      # px - ignore micro-tremors (user requested 3)
MICRO_LIMIT = 5      # px - stabilizer threshold
MICRO_GAZ   = 0.50   # micro-stabilizer multiplier (50% speed)
VEL_CAP     = 150    # px/frame - hard cap to suppress sensor glitches

# -- Pinch click ---------------------------------------------------------------
PINCH_RATIO  = 0.28  # dist/hand-size threshold
DEBOUNCE_SEC = 0.80  # minimum seconds between clicks

# -- Mode hysteresis -----------------------------------------------------------
MODE_HOLD    = 4     # frames needed before a mode change fires

# -- Swipe ---------------------------------------------------------------------
SWIPE_BUF_LEN   = 12   # rolling palm-X history (frames)
SWIPE_MIN_DELTA = 90   # px - minimum displacement to register a swipe
SWIPE_DIR_RATIO = 0.65 # fraction of moves that must agree on direction
SWIPE_COOLDOWN  = 2.0  # seconds before another swipe can fire

# -- Static gestures -----------------------------------------------------------
STATIC_BUF_LEN  = 8   # frames in rolling buffer
STATIC_MIN_HITS = 6   # frames that must match before action fires

# -- Mediapipe setup (Fallback for compatibility) ----------------------------
try:
    mp_hands  = mp.solutions.hands
    mp_draw   = mp.solutions.drawing_utils
    mp_styles = mp.solutions.drawing_styles
except AttributeError:
    # Attempt to import directly if the top-level package is missing submodules
    import mediapipe.solutions.hands as mp_hands
    import mediapipe.solutions.drawing_utils as mp_draw
    import mediapipe.solutions.drawing_styles as mp_styles

pyautogui.FAILSAFE = False


# -- Helpers -------------------------------------------------------------------

def _fingers_up(lm) -> list[bool]:
    """Return [thumb, index, middle, ring, pinky] up-state."""
    tips = [4, 8, 12, 16, 20]
    pip  = [3, 6, 10, 14, 18]
    up   = []
    # thumb: compare x (flipped by mirror)
    up.append(lm[tips[0]].x < lm[pip[0]].x)
    # other fingers: tip y < pip y means extended
    for i in range(1, 5):
        up.append(lm[tips[i]].y < lm[pip[i]].y)
    return up


def _classify_hand(lm) -> str:
    """Return CURSOR | SWIPE | FIST | IDLE."""
    fu = _fingers_up(lm)
    n_up = sum(fu)
    if fu[1] and not fu[2] and not fu[3] and not fu[4]:
        return "CURSOR"
    if n_up >= 4:
        return "SWIPE"
    if n_up == 0:
        return "FIST"
    return "IDLE"


def _palm_center_norm(lm):
    """Normalised (x, y) of palm centre."""
    pts = [0, 5, 9, 13, 17]
    xs  = sum(lm[i].x for i in pts) / len(pts)
    ys  = sum(lm[i].y for i in pts) / len(pts)
    return xs, ys


def _choose_primary(hands):
    """Pick the primary hand."""
    best = None
    for hd, lm in hands:
        score = sum(_fingers_up(lm))
        if best is None or score > best[2]:
            best = (hd, lm, score)
    return best


def _execute_swipe(direction: str) -> None:
    if direction == "LEFT":
        pyautogui.hotkey("alt", "shift", "tab")
        print("[GESTURE] Swipe LEFT -> Alt+Shift+Tab", flush=True)
    elif direction == "RIGHT":
        pyautogui.hotkey("alt", "tab")
        print("[GESTURE] Swipe RIGHT -> Alt+Tab", flush=True)


# -- Swipe detector ------------------------------------------------------------

class SwipeDetector:
    def __init__(self) -> None:
        self._buf: deque[float]  = deque(maxlen=SWIPE_BUF_LEN)
        self.last_fire_time: float = 0.0

    def add(self, x_px: float) -> None:
        self._buf.append(x_px)

    def detect(self) -> str | None:
        if len(self._buf) < SWIPE_BUF_LEN:
            return None
        if (time.monotonic() - self.last_fire_time) < SWIPE_COOLDOWN:
            return None
        pts   = list(self._buf)
        delta = pts[-1] - pts[0]
        if abs(delta) < SWIPE_MIN_DELTA:
            return None
        diffs = [pts[i+1] - pts[i] for i in range(len(pts)-1)]
        pos   = sum(1 for d in diffs if d > 0)
        neg   = len(diffs) - pos
        if delta > 0 and pos / len(diffs) >= SWIPE_DIR_RATIO:
            self.last_fire_time = time.monotonic()
            self._buf.clear()
            return "RIGHT"
        if delta < 0 and neg / len(diffs) >= SWIPE_DIR_RATIO:
            self.last_fire_time = time.monotonic()
            self._buf.clear()
            return "LEFT"
        return None


# -- Static gesture detector --------------------------------------------------

class StaticGestureDetector:
    def __init__(self) -> None:
        self._fist_buf  : deque[int] = deque([0]*STATIC_BUF_LEN, maxlen=STATIC_BUF_LEN)
        self._palms_buf : deque[int] = deque([0]*STATIC_BUF_LEN, maxlen=STATIC_BUF_LEN)
        self._fist_fired  = False
        self._palms_fired = False

    def update(self, hands) -> None:
        labels = [_classify_hand(lm) for _, lm in hands]
        fist_hit  = int("FIST" in labels)
        palms_hit = int(sum(l == "SWIPE" for l in labels) >= 2)

        self._fist_buf.append(fist_hit)
        self._palms_buf.append(palms_hit)

        if sum(self._fist_buf) >= STATIC_MIN_HITS and not self._fist_fired:
            pyautogui.hotkey("win", "down")
            self._fist_fired = True
            print("[GESTURE] FIST -> minimize window", flush=True)
        elif sum(self._fist_buf) < STATIC_MIN_HITS // 2:
            self._fist_fired = False

        if sum(self._palms_buf) >= STATIC_MIN_HITS and not self._palms_fired:
            pyautogui.hotkey("win", "up")
            self._palms_fired = True
            print("[GESTURE] BOTH PALMS -> maximize window", flush=True)
        elif sum(self._palms_buf) < STATIC_MIN_HITS // 2:
            self._palms_fired = False


# -- Cursor state -------------------------------------------------------------

class _CursorState:
    __slots__ = ("sx", "sy", "initialized")

    def __init__(self) -> None:
        self.sx: float = 0.0
        self.sy: float = 0.0
        self.initialized: bool = False


def _move_cursor(
    raw_x: float,
    raw_y: float,
    state: _CursorState,
    screen_w: int,
    screen_h: int,
) -> tuple[float, float]:
    """Apply the full cursor pipeline (no buffers)."""
    if not state.initialized:
        state.sx, state.sy = raw_x, raw_y
        state.initialized = True
        return raw_x, raw_y

    # 1. Exponential smoothing
    new_sx = ALPHA * raw_x + (1.0 - ALPHA) * state.sx
    new_sy = ALPHA * raw_y + (1.0 - ALPHA) * state.sy

    # 2. Velocity cap
    dx = new_sx - state.sx
    dy = new_sy - state.sy
    dist = math.hypot(dx, dy)
    if dist > VEL_CAP:
        scale = VEL_CAP / dist
        dx *= scale
        dy *= scale
        new_sx = state.sx + dx
        new_sy = state.sy + dy

    # 3. Dead zone (Anti-jitter)
    if abs(dx) < DEAD_ZONE: dx = 0
    if abs(dy) < DEAD_ZONE: dy = 0

    # 4. Micro-stabilizer (Smooth small moves)
    if abs(dx) < MICRO_LIMIT: dx *= MICRO_GAZ
    if abs(dy) < MICRO_LIMIT: dy *= MICRO_GAZ

    # 5. Sensitivity + Optional boost
    boost = 1.20 if (abs(dx) > 10 or abs(dy) > 10) else 1.0
    dx *= SENS * boost
    dy *= SENS * boost

    # 6. Clamp + Output
    result_x = max(0.0, min(float(screen_w), state.sx + dx))
    result_y = max(0.0, min(float(screen_h), state.sy + dy))

    state.sx, state.sy = new_sx, new_sy
    print(f"[CURSOR] dx, dy stabilized", flush=True) 
    return result_x, result_y


# -- Main Entry Point ----------------------------------------------------------

def start_gesture_detection(callback=None) -> None:
    """
    Main vision loop. Matches main.py expectations.
    """
    screen_w, screen_h = pyautogui.size()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[GESTURE] ERROR: Cannot open webcam.", flush=True)
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)

    cursor_state = _CursorState()
    swiper       = SwipeDetector()
    static_det   = StaticGestureDetector()

    pinch_active    = False
    last_click_time = 0.0
    last_swipe_time = 0.0

    current_mode   = "IDLE"
    pending_mode   = "IDLE"
    mode_hold_cnt  = 0
    MARGIN         = 0.05

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=2,
        min_detection_confidence=0.60,
        min_tracking_confidence=0.55,
    ) as hands_model:

        print("[GESTURE] Ultron vision v8 active.", flush=True)

        while True:
            ok, frame = cap.read()
            if not ok: continue

            frame = cv2.flip(frame, 1)
            h, w  = frame.shape[:2]
            rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res   = hands_model.process(rgb)
            now   = time.monotonic()

            hands: list[tuple] = []
            if res.multi_hand_landmarks and res.multi_handedness:
                for hd, lm_obj in zip(res.multi_handedness, res.multi_hand_landmarks):
                    mp_draw.draw_landmarks(
                        frame, lm_obj, mp_hands.HAND_CONNECTIONS,
                        mp_styles.get_default_hand_landmarks_style(),
                        mp_styles.get_default_hand_connections_style(),
                    )
                    hands.append((hd.classification[0].label, lm_obj.landmark))

            static_det.update(hands)

            # Mode selection
            if hands:
                _, lm, _ = _choose_primary(hands)
                raw_mode = _classify_hand(lm)
                new_mode = current_mode
                if raw_mode in ("SWIPE", "FIST"):
                    new_mode = "SWIPE" if raw_mode == "SWIPE" else current_mode
                elif raw_mode == "CURSOR":
                    new_mode = "CURSOR"
                else:
                    new_mode = "IDLE"

                if new_mode != pending_mode:
                    pending_mode, mode_hold_cnt = new_mode, 0
                else:
                    mode_hold_cnt += 1
                    if mode_hold_cnt >= MODE_HOLD: current_mode = pending_mode
            else:
                pending_mode = "IDLE"
                mode_hold_cnt += 1
                if mode_hold_cnt >= MODE_HOLD: current_mode = "IDLE"

            # CURSOR Logic
            if current_mode == "CURSOR" and hands:
                _, lm, _ = _choose_primary(hands)
                nx, ny   = lm[8].x, lm[8].y
                nx_c     = max(MARGIN, min(1.0 - MARGIN, nx))
                ny_c     = max(MARGIN, min(1.0 - MARGIN, ny))
                raw_sx   = (nx_c - MARGIN) / (1.0 - 2*MARGIN) * screen_w
                raw_sy   = (ny_c - MARGIN) / (1.0 - 2*MARGIN) * screen_h

                sx, sy   = _move_cursor(raw_sx, raw_sy, cursor_state, screen_w, screen_h)
                pyautogui.moveTo(int(sx), int(sy), _pause=False)

                # Pinch Click
                t_tip = np.array([lm[4].x*w, lm[4].y*h])
                i_tip = np.array([lm[8].x*w, lm[8].y*h])
                wrist = np.array([lm[0].x*w, lm[0].y*h])
                m_tip = np.array([lm[12].x*w, lm[12].y*h])
                dist  = float(np.linalg.norm(t_tip - i_tip))
                hsize = float(np.linalg.norm(wrist - m_tip))

                if dist < max(1.0, hsize * PINCH_RATIO):
                    if not pinch_active and (now - last_click_time) >= DEBOUNCE_SEC:
                        pyautogui.click()
                        pinch_active, last_click_time = True, now
                        print("[CURSOR] Click", flush=True)
                else:
                    pinch_active = False

                cv2.circle(frame, (int(nx*w), int(ny*h)), 14, (0, 50, 220), -1)

            # SWIPE Logic
            elif current_mode == "SWIPE" and hands:
                _, lm, _ = _choose_primary(hands)
                cx_n, _  = _palm_center_norm(lm)
                swiper.add(cx_n * w)
                d = swiper.detect()
                if d and (now - last_swipe_time) >= SWIPE_COOLDOWN:
                    last_swipe_time = now
                    _execute_swipe(d)
                    if callback: callback(d)

            # Badge
            badge = {"IDLE":(80,80,80),"CURSOR":(160,0,220),"SWIPE":(0,200,80)}.get(current_mode,(0,0,0))
            cv2.rectangle(frame, (0,0), (220,50), (0,0,0), -1)
            cv2.putText(frame, f"MODE: {current_mode}", (8,34), 0, 0.9, badge, 2)

            cv2.imshow("ULTRON v8", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"): break

    cap.release()
    cv2.destroyAllWindows()
