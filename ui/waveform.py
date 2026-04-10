"""
ULTRON Waveform UI — Windowed Cinematic Orb
============================================
Standard resizable window (NOT fullscreen).
Users can Alt+Tab away freely.
Qt runs in a subprocess — zero interference with audio stack.

API:
    wf = WaveformUI()
    wf.start()
    wf.set_speaking(amplitude)   # 0.0 – 1.0
    wf.set_idle()
    wf.stop()
"""

import math
import multiprocessing
import sys
import time
from typing import Optional

WINDOW_W = 420
WINDOW_H = 420


# ═══════════════════════════════════════════════════════════════════════
# Child subprocess — Qt runs here on its own main thread
# ═══════════════════════════════════════════════════════════════════════
def _waveform_process(amp_val):
    try:
        from PyQt5.QtWidgets import QApplication, QWidget, QDesktopWidget
        from PyQt5.QtCore    import Qt, QTimer, QRectF, QPointF
        from PyQt5.QtGui     import (QPainter, QColor, QRadialGradient,
                                     QPen, QBrush, QPolygonF, QFont)
    except ImportError:
        return

    class OrbWindow(QWidget):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("ULTRON")
            self.setFixedSize(WINDOW_W, WINDOW_H)

            # Normal window — frameless for aesthetics but NOT always-on-top
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
            self.setAttribute(Qt.WA_TranslucentBackground, True)

            # Centre on screen
            screen = QDesktopWidget().availableGeometry(0)
            self.move(
                screen.center().x() - WINDOW_W // 2,
                screen.center().y() - WINDOW_H // 2,
            )

            self._phase    = 0.0
            self._n        = 72
            self._wave     = [0.0] * self._n
            self._amp_s    = 0.0   # smoothed amplitude

            self._timer = QTimer(self)
            self._timer.timeout.connect(self._tick)
            self._timer.start(16)

        def _tick(self):
            self._phase += 0.045
            target = float(amp_val.value)
            self._amp_s = 0.25 * target + 0.75 * self._amp_s

            amp = self._amp_s
            if amp > 0.02:
                for i in range(self._n):
                    f1 = 3.2 + i * 0.17
                    f2 = 1.7 + i * 0.06
                    n = (math.sin(self._phase * f1 + i * 0.45) * 0.55 +
                         math.sin(self._phase * f2 + i * 0.9)  * 0.30 +
                         math.sin(self._phase * 6.5 + i * 0.3) * 0.15)
                    self._wave[i] = n * amp
            else:
                b = math.sin(self._phase * 0.52) * 0.11
                for i in range(self._n):
                    self._wave[i] = b + math.sin(self._phase * 1.1 + i * 0.09) * 0.025

            self.update()

        def paintEvent(self, event):
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing, True)

            W, H   = self.width(), self.height()
            cx, cy = W // 2, H // 2
            amp    = self._amp_s
            base_r = min(W, H) * 0.29
            max_sp = base_r * 0.36

            # Background circle (dark)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(8, 0, 0, 200))
            p.drawEllipse(cx - int(base_r*1.65), cy - int(base_r*1.65),
                          int(base_r*3.3), int(base_r*3.3))

            # Glow halos
            for radius, alpha in [(base_r*2.1, 14), (base_r*1.65, 30), (base_r*1.3, 55)]:
                r = int(radius)
                g = QRadialGradient(cx, cy, r)
                g.setColorAt(0.0, QColor(255, 35, 35, alpha))
                g.setColorAt(1.0, QColor(0, 0, 0, 0))
                p.setBrush(QBrush(g)); p.setPen(Qt.NoPen)
                p.drawEllipse(cx-r, cy-r, r*2, r*2)

            # Outer waveform ring
            n = self._n
            pts = []
            for i in range(n):
                angle = (2*math.pi*i/n) - math.pi/2
                r     = max(base_r*0.45, base_r + self._wave[i] * max_sp)
                pts.append(QPointF(cx + r*math.cos(angle), cy + r*math.sin(angle)))
            pts.append(pts[0])
            poly = QPolygonF(pts)
            p.setPen(QPen(QColor(200, 20, 20, 150), 3)); p.setBrush(Qt.NoBrush)
            p.drawPolyline(poly)
            p.setPen(QPen(QColor(255, 65, 65, 220), 1.5))
            p.drawPolyline(poly)

            # Inner ring (offset phase)
            pts2 = []
            for i in range(n):
                angle = (2*math.pi*i/n) - math.pi/2 + 0.1
                r     = max(base_r*0.3, base_r*0.68 + self._wave[(i+n//4)%n]*max_sp*0.45)
                pts2.append(QPointF(cx + r*math.cos(angle), cy + r*math.sin(angle)))
            pts2.append(pts2[0])
            p.setPen(QPen(QColor(255, 80, 80, 100), 1))
            p.drawPolyline(QPolygonF(pts2))

            # Core orb
            cr = max(10, int(base_r*0.40 + self._wave[0]*max_sp*0.3))
            cg = QRadialGradient(cx, cy, cr)
            cg.setColorAt(0.0, QColor(255, 110, 110, 230))
            cg.setColorAt(0.4, QColor(210,  35,  35, 190))
            cg.setColorAt(0.8, QColor(130,   8,   8, 110))
            cg.setColorAt(1.0, QColor(50,    0,   0,  30))
            p.setBrush(QBrush(cg)); p.setPen(Qt.NoPen)
            p.drawEllipse(cx-cr, cy-cr, cr*2, cr*2)

            # Label
            font = QFont("Courier New", 11, QFont.Bold)
            p.setFont(font)
            p.setPen(QColor(255, 55, 55, 160))
            p.drawText(QRectF(0, cy + int(base_r*1.22), W, 28),
                       Qt.AlignHCenter, "U L T R O N")

            p.end()

        def mousePressEvent(self, event):
            """Allow dragging the frameless window."""
            from PyQt5.QtCore import Qt
            if event.button() == Qt.LeftButton:
                self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

        def mouseMoveEvent(self, event):
            from PyQt5.QtCore import Qt
            if event.buttons() == Qt.LeftButton and hasattr(self, '_drag_pos'):
                self.move(event.globalPos() - self._drag_pos)

    app = QApplication(sys.argv)
    win = OrbWindow()
    win.show()
    print("[UI] Waveform window active.", flush=True)
    app.exec_()


# ═══════════════════════════════════════════════════════════════════════
# Public API
# ═══════════════════════════════════════════════════════════════════════
class WaveformUI:
    """Subprocess-based orb window — safe, non-blocking, draggable."""

    def __init__(self):
        self._proc: Optional[multiprocessing.Process] = None
        self._amp  = multiprocessing.Value('d', 0.0)

    def start(self):
        if self._proc and self._proc.is_alive():
            return
        self._proc = multiprocessing.Process(
            target=_waveform_process,
            args=(self._amp,),
            daemon=True,
            name="WaveformProc"
        )
        self._proc.start()
        print("[UI] Waveform orb started (windowed).", flush=True)

    def set_speaking(self, amplitude: float = 0.8):
        self._amp.value = max(0.0, min(1.0, float(amplitude)))

    def set_idle(self):
        self._amp.value = 0.0

    def update_amplitude(self, rms: float, max_rms: float = 3500.0):
        self._amp.value = min(1.0, rms / max(max_rms, 1.0))

    def stop(self):
        if self._proc and self._proc.is_alive():
            self._proc.terminate()
            self._proc.join(timeout=2)
        print("[UI] Waveform orb stopped.", flush=True)


# Singleton
_ui: Optional[WaveformUI] = None

def get_waveform_ui() -> WaveformUI:
    global _ui
    if _ui is None:
        _ui = WaveformUI()
    return _ui


# Demo
if __name__ == "__main__":
    import random
    multiprocessing.freeze_support()
    ui = WaveformUI()
    ui.start()
    time.sleep(1.2)
    for _ in range(8):
        ui.set_speaking(random.uniform(0.3, 1.0))
        time.sleep(0.5)
    ui.set_idle()
    time.sleep(3)
    ui.stop()
