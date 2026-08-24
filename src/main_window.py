import os
import threading
import time
from PyQt5.QtWidgets import (
    QWidget, QLabel, QMenu, QAction, QActionGroup,
    QMessageBox, QApplication
)
from PyQt5.QtCore import Qt, QPoint, QPropertyAnimation, QSize, pyqtProperty
from PyQt5.QtGui import QPixmap, QFont, QCursor

from resources import skin_dir, skin_list
from settings import Settings
from counter import Counter
from sound import play_sound
from float_text import FloatText
from reset_scheduler import ResetScheduler
from global_click import GlobalClickMonitor


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.settings = Settings()
        self.counter = Counter()

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        # 关键：先设窗口标志、再设透明属性，顺序不能反（反了透明会失效变白底）
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setStyleSheet("background: transparent;")

        # 功德数字（先创建，load_skin 会用到位置）
        self.count_label = QLabel(self)
        self.count_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        self.count_label.setStyleSheet("color: #FFD700; background: transparent;")

        # 皮肤 QLabel
        self.skin_label = QLabel(self)
        self.skin_label.setScaledContents(True)
        self.load_skin(self.settings.get('skin'))

        self.update_count_display()
        self.count_label.raise_()  # 确保数字在最上层

        # 拖动相关
        self.drag_pos = None
        self.press_pos = None

        # 缩放动画/浮字：点击时才创建
        self._scale_anim = None
        self._scale_factor = 1.0

        # 延迟保存：用纯 Python 后台线程（不碰 Qt 对象，避免之前 Qt 定时器引发的崩溃）
        self._save_lock = threading.Lock()   # 写盘锁，防止后台线程和退出保存同时写文件
        self._dirty = False                  # 有未保存的计数改动
        self._last_click_time = 0.0          # 最近一次点击的时间
        threading.Thread(target=self._save_loop, daemon=True).start()

        # 全局点击监控
        self.global_monitor = GlobalClickMonitor(self)
        self.global_monitor.clicked.connect(self.on_merit)
        if self.settings.get('mode') == 'B':
            self.global_monitor.start()

        # 定时归零
        self.scheduler = ResetScheduler(self.settings, self.counter)
        self.scheduler.reset_needed.connect(self.do_reset)
        self.scheduler.check()

        # 恢复位置或默认右下角
        x = self.settings.get('window_x')
        y = self.settings.get('window_y')
        if x is not None and y is not None:
            self.move(int(x), int(y))
        else:
            screen = QApplication.primaryScreen().geometry()
            self.move(screen.width() - self.width() - 20,
                      screen.height() - self.height() - 60)

    def load_skin(self, filename):
        path = os.path.join(skin_dir(), filename)
        if not os.path.exists(path):
            path = os.path.join(skin_dir(), 'wood.png')
        self.pixmap = QPixmap(path)
        max_size = 200
        w, h = self.pixmap.width(), self.pixmap.height()
        if w > max_size or h > max_size:
            ratio = min(max_size / w, max_size / h)
            w, h = int(w * ratio), int(h * ratio)
        # 原始基准尺寸（缩放比例为1时的大小），实际大小由缩放比例决定
        self._raw_base = QSize(w, h)
        self.apply_size()

    def apply_size(self):
        """按缩放比例计算并套用实际窗口/皮肤大小"""
        scale = self.settings.get('scale') or 1.0
        w = max(20, int(self._raw_base.width() * scale))
        h = max(20, int(self._raw_base.height() * scale))
        # 缩放动画的基准 = 当前显示尺寸，动画结束能恢复原样
        self._base_size = QSize(w, h)
        self.skin_label.setPixmap(self.pixmap)
        self.skin_label.setFixedSize(w, h)
        self.setFixedSize(w, h)
        self._place_count_label()

    def _place_count_label(self):
        """把功德数字放到右上角、右对齐，保证多位数不被裁掉"""
        self.count_label.adjustSize()
        x = self.width() - self.count_label.width() - 6
        self.count_label.move(max(0, x), 5)

    def update_count_display(self):
        self.count_label.setText(str(self.counter.count))
        self._place_count_label()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.press_pos = event.globalPos()
            self.drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self.drag_pos:
            self.move(event.globalPos() - self.drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.press_pos:
            if (event.globalPos() - self.press_pos).manhattanLength() < 5:
                self.on_merit()
            self.press_pos = None
            event.accept()

    def on_merit(self):
        self.counter.add()
        self._dirty = True
        self._last_click_time = time.time()
        self.update_count_display()
        if self.settings.get('sound_on'):
            play_sound()
        self.show_float_text()
        self.animate_tap()

    def _save_loop(self):
        """后台线程：点完停手超过 1 秒且计数有改动时，才把计数写进 data.json。
        只做纯文件操作，完全不碰 Qt 对象，线程永远不退出（daemon）。"""
        while True:
            time.sleep(0.5)
            if self._dirty and time.time() - self._last_click_time >= 1.0:
                with self._save_lock:
                    try:
                        self.counter.save()
                        self._dirty = False
                    except Exception:
                        pass

    def show_float_text(self):
        ft = FloatText(self, "功德+1")
        ft.move(self.width() // 2 - ft.width() // 2,
                self.height() // 2 - 30)
        ft.show()

    def animate_tap(self):
        # 先停掉旧动画并复位，防止快速连点卡在缩小的状态
        if self._scale_anim is not None:
            self._scale_anim.stop()
        self.scaleFactor = 1.0
        self._scale_anim = QPropertyAnimation(self, b"scaleFactor")
        self._scale_anim.setDuration(150)
        self._scale_anim.setKeyValueAt(0, 1.0)
        self._scale_anim.setKeyValueAt(0.5, 0.9)
        self._scale_anim.setKeyValueAt(1, 1.0)
        self._scale_anim.start()

    @pyqtProperty(float)
    def scaleFactor(self):
        return self._scale_factor

    @scaleFactor.setter
    def scaleFactor(self, value):
        self._scale_factor = value
        # 以基准显示尺寸为准缩放，窗口/标签不会超出窗口范围
        base = self._base_size
        new_w = max(1, int(base.width() * value))
        new_h = max(1, int(base.height() * value))
        scaled = self.pixmap.scaled(new_w, new_h, Qt.KeepAspectRatio, Qt.FastTransformation)
        self.skin_label.setPixmap(scaled)
        self.skin_label.setFixedSize(new_w, new_h)
        # 保持居中
        dx = (base.width() - new_w) // 2
        dy = (base.height() - new_h) // 2
        self.skin_label.move(dx, dy)

    def do_reset(self):
        with self._save_lock:
            self.counter.reset(record_history=True)  # reset 内部已写盘
        self._dirty = False  # 复位已落盘，后台线程不要再重复写
        self.update_count_display()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        # 菜单单独设白底黑字，防止继承主窗口的"全透明"样式导致菜单变黑
        menu.setStyleSheet("""
            QMenu {
                background-color: #FFFFFF;
                color: #000000;
                border: 1px solid #CCCCCC;
            }
            QMenu::item {
                background-color: transparent;
                color: #000000;
                padding: 6px 24px 6px 20px;
            }
            QMenu::item:selected {
                background-color: #E6F0FF;
                color: #000000;
            }
            QMenu::separator {
                height: 1px;
                background: #E0E0E0;
                margin: 4px 8px;
            }
        """)

        # 切换皮肤
        skin_menu = menu.addMenu("切换皮肤")
        group = QActionGroup(self)
        current = self.settings.get('skin')
        for name in skin_list():
            act = QAction(name, self, checkable=True)
            act.setChecked(name == current)
            act.triggered.connect(lambda checked, n=name: self.change_skin(n))
            group.addAction(act)
            skin_menu.addAction(act)

        # 大小（也可以直接在木鱼上滚动滚轮微调）
        size_menu = menu.addMenu("大小")
        for label, s in [("小", 0.7), ("标准", 1.0), ("大", 1.4), ("特大", 1.8)]:
            act = QAction(label, self, checkable=True)
            act.setChecked(abs((self.settings.get('scale') or 1.0) - s) < 0.01)
            act.triggered.connect(lambda checked, ss=s: self.set_scale(ss))
            size_menu.addAction(act)

        # 模式
        mode_menu = menu.addMenu("模式")
        mode_a = QAction("模式A：点木鱼计数", self, checkable=True)
        mode_b = QAction("模式B：全局点击计数", self, checkable=True)
        mode_a.setChecked(self.settings.get('mode') == 'A')
        mode_b.setChecked(self.settings.get('mode') == 'B')
        mode_a.triggered.connect(lambda: self.set_mode('A'))
        mode_b.triggered.connect(lambda: self.set_mode('B'))
        mode_menu.addAction(mode_a)
        mode_menu.addAction(mode_b)

        # 归零周期
        reset_menu = menu.addMenu("归零周期")
        for label, key in [("不归零", "none"), ("每天", "daily"),
                           ("每周", "weekly"), ("每月", "monthly")]:
            act = QAction(label, self, checkable=True)
            act.setChecked(self.settings.get('reset_period') == key)
            act.triggered.connect(lambda checked, k=key: self.set_reset_period(k))
            reset_menu.addAction(act)

        # 音效
        sound_act = QAction("音效", self, checkable=True)
        sound_act.setChecked(self.settings.get('sound_on'))
        sound_act.triggered.connect(lambda checked: self.settings.set('sound_on', checked))
        menu.addAction(sound_act)

        # 功德历史
        hist_act = QAction("查看功德历史", self)
        hist_act.triggered.connect(self.show_history)
        menu.addAction(hist_act)

        menu.addSeparator()
        quit_act = QAction("退出", self)
        quit_act.triggered.connect(self.quit_app)
        menu.addAction(quit_act)

        menu.exec_(QCursor.pos())

    def wheelEvent(self, event):
        """在木鱼上滚动鼠标滚轮：向上放大、向下缩小"""
        delta = event.angleDelta().y()
        if delta == 0:
            return
        step = 0.1 if delta > 0 else -0.1
        scale = round((self.settings.get('scale') or 1.0) + step, 1)
        scale = max(0.5, min(2.0, scale))  # 最小一半、最大两倍
        self.set_scale(scale)
        event.accept()

    def set_scale(self, scale):
        self.settings.set('scale', scale)
        self.apply_size()

    def change_skin(self, name):
        self.settings.set('skin', name)
        self.load_skin(name)

    def set_mode(self, mode):
        self.settings.set('mode', mode)
        if mode == 'B':
            self.global_monitor.start()
        else:
            self.global_monitor.stop()

    def set_reset_period(self, period):
        self.settings.set('reset_period', period)
        self.scheduler.check()

    def show_history(self):
        hist = self.counter.history
        if not hist:
            box = QMessageBox(QMessageBox.Information, "功德历史", "暂无记录", QMessageBox.Ok, self)
            box.setStyleSheet("QMessageBox { background-color: #FFFFFF; }"
                              " QMessageBox QLabel { color: #000000; }"
                              " QPushButton { background-color: #F2F2F2; color: #000000; padding: 4px 16px; }")
            box.exec_()
            return
        lines = []
        for item in hist[-20:]:
            lines.append(f"{item['time'][:10]}  累计 {item['amount']} 功德")
        box = QMessageBox(QMessageBox.Information, "功德历史", "\n".join(lines), QMessageBox.Ok, self)
        box.setStyleSheet("QMessageBox { background-color: #FFFFFF; }"
                          " QMessageBox QLabel { color: #000000; }"
                          " QPushButton { background-color: #F2F2F2; color: #000000; padding: 4px 16px; }")
        box.exec_()

    def quit_app(self):
        with self._save_lock:
            self.counter.save()  # 退出前把最后计数落盘
        self.settings.set('window_x', self.x())
        self.settings.set('window_y', self.y())
        QApplication.instance().quit()

    def closeEvent(self, event):
        with self._save_lock:
            self.counter.save()  # 退出前把最后计数落盘
        self.settings.set('window_x', self.x())
        self.settings.set('window_y', self.y())
        event.accept()
