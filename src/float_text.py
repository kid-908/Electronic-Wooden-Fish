from PyQt5.QtWidgets import QLabel, QGraphicsOpacityEffect
from PyQt5.QtCore import Qt, QPropertyAnimation, QPoint
from PyQt5.QtGui import QFont


class FloatText(QLabel):
    def __init__(self, parent, text="功德+1"):
        super().__init__(text, parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        self.setStyleSheet("color: #FFD700; font-size: 20px; font-weight: bold; background: transparent;")
        self.adjustSize()

        # 淡出
        self.effect = QGraphicsOpacityEffect(self)
        self.effect.setOpacity(1.0)
        self.setGraphicsEffect(self.effect)
        self.anim_opacity = QPropertyAnimation(self.effect, b"opacity")
        self.anim_opacity.setDuration(800)
        self.anim_opacity.setStartValue(1.0)
        self.anim_opacity.setEndValue(0.0)
        self.anim_opacity.start()

        # 上浮
        self.anim_pos = QPropertyAnimation(self, b"pos")
        self.anim_pos.setDuration(800)
        start_pos = self.pos()
        self.anim_pos.setStartValue(start_pos)
        self.anim_pos.setEndValue(QPoint(start_pos.x(), start_pos.y() - 60))
        self.anim_pos.finished.connect(self.deleteLater)
        self.anim_pos.start()
