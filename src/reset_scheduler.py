from datetime import datetime
from PyQt5.QtCore import QTimer, QObject, pyqtSignal


class ResetScheduler(QObject):
    reset_needed = pyqtSignal()

    def __init__(self, settings, counter):
        super().__init__()
        self.settings = settings
        self.counter = counter
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(60 * 1000)  # 每分钟检查

    def check(self):
        period = self.settings.get('reset_period')
        if period == 'none':
            return
        last = self.counter.last_reset
        if last is None:
            self.reset_needed.emit()
            return
        last_dt = datetime.fromisoformat(last)
        now = datetime.now()
        if period == 'daily':
            if now.date() != last_dt.date():
                self.reset_needed.emit()
        elif period == 'weekly':
            current_week = now.isocalendar()[1]
            last_week = last_dt.isocalendar()[1]
            if current_week != last_week or now.year != last_dt.year:
                self.reset_needed.emit()
        elif period == 'monthly':
            if now.month != last_dt.month or now.year != last_dt.year:
                self.reset_needed.emit()
