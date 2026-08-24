import ctypes
import ctypes.wintypes
from PyQt5.QtCore import QTimer, QObject, pyqtSignal, QPoint


class GlobalClickMonitor(QObject):
    clicked = pyqtSignal()

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.prev_state = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)

    def start(self):
        self.timer.start(15)  # 15ms 轮询（人手速极限约 15次/秒，15ms 完全够用，比 5ms 省 CPU）

    def stop(self):
        self.timer.stop()

    def poll(self):
        state = bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)
        if state and not self.prev_state:
            if not self._cursor_in_window():
                self.clicked.emit()
        self.prev_state = state

    def _cursor_in_window(self):
        pt = ctypes.wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        geo = self.window.geometry()
        return geo.contains(QPoint(pt.x, pt.y))
