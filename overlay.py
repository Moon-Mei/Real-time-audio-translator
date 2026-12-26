"""Luồng 3: thanh phụ đề nổi, và phần nối nó với thu âm và dịch."""
import os
import queue
import threading
from collections import deque

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QPainter
from PySide6.QtWidgets import (
    QApplication, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPushButton,
    QSlider, QStyle, QSystemTrayIcon, QMenu, QVBoxLayout, QWidget,
)

from audio import listen
from translate import Translator


class Engine(QObject):
    """Chạy thu âm và dịch ở luồng riêng, báo kết quả về giao diện bằng signal."""
    ready = Signal()
    subtitle = Signal(str)
    failed = Signal(str)

    def __init__(self, model, lang):
        super().__init__()
        self.model, self.lang = model, lang
        self.q = queue.Queue(maxsize=3)
        self.stop_flag = None  # None: đang tắt

    def load(self):
        threading.Thread(target=self._translate_loop, daemon=True).start()

    def start(self):
        self.stop_flag = threading.Event()
        threading.Thread(target=listen, args=(self.q, self.stop_flag), daemon=True).start()

    def stop(self):
        if self.stop_flag:
            self.stop_flag.set()
        self.stop_flag = None

    def _translate_loop(self):
        try:
            translate = Translator(self.model, self.lang)
        except Exception as e:
            self.failed.emit(str(e))
            return
        self.ready.emit()
        while True:
            item = self.q.get()
            try:
                if isinstance(item, Exception):
                    raise item
                stop_flag, audio = item
                _, text = translate(audio)
                if text and not stop_flag.is_set():  # đã tắt thì bỏ câu đang dịch dở
                    self.subtitle.emit(text)
            except Exception as e:
                self.failed.emit(str(e))


class Overlay(QWidget):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.font_size, self.opacity = 24, 60  # cỡ chữ (px), độ đậm nền (%)
        self.lines = deque(maxlen=2)  # hai câu gần nhất, để kịp đọc khi nói nhanh
        self.drag_from = None

        self.setWindowTitle("JP Live Subtitles")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.label = QLabel(alignment=Qt.AlignCenter, wordWrap=True)
        self.label.setTextFormat(Qt.PlainText)
        shadow = QGraphicsDropShadowEffect(blurRadius=6, color=QColor("black"))
        shadow.setOffset(0, 0)
        self.label.setGraphicsEffect(shadow)  # đọc được cả khi nền gần trong suốt

        self.power = self._button("Bật", "Bật hoặc tắt dịch", self.toggle)
        self.power.setEnabled(False)
        slider = QSlider(Qt.Horizontal, minimum=5, maximum=100, value=self.opacity)
        slider.setMaximumWidth(160)
        slider.setToolTip("Độ đậm của nền")
        slider.setAccessibleName("Độ đậm của nền")
        slider.valueChanged.connect(self.set_opacity)

        self.controls = QWidget()
        row = QHBoxLayout(self.controls)
        row.setContentsMargins(0, 0, 0, 0)
        for w in (
            self.power,
            self._button("A−", "Chữ nhỏ hơn", lambda: self.set_font_size(self.font_size - 2)),
            self._button("A+", "Chữ to hơn", lambda: self.set_font_size(self.font_size + 2)),
            slider,
            self._button("Khóa", "Ẩn nút và cho chuột bấm xuyên qua", lambda: self.set_locked(True)),
            self._button("Thoát", "Đóng app", QApplication.quit),
        ):
            row.addWidget(w)
        row.insertStretch(4)  # đẩy Khóa và Thoát sang phải

        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        layout.addWidget(self.controls)
        self.controls.setStyleSheet(
            "QPushButton{color:white;background:#444;border:1px solid #777;border-radius:4px;padding:4px 10px}"
            "QPushButton:hover,QPushButton:focus{background:#666}QPushButton:disabled{color:#999}")

        # Khi đã khóa, thanh không nhận chuột nữa, nên phải mở khóa từ khay hệ thống.
        self.lock_action = QAction("Khóa thanh phụ đề", self, checkable=True)
        self.lock_action.toggled.connect(self.set_locked)
        menu = QMenu(self)
        menu.addAction(self.lock_action)
        menu.addAction("Thoát", QApplication.quit)
        self.tray = QSystemTrayIcon(self.style().standardIcon(QStyle.SP_MediaPlay), self)
        self.tray.setToolTip("JP Live Subtitles")
        self.tray.setContextMenu(menu)
        self.tray.show()

        self.clear_timer = QTimer(self, singleShot=True, interval=8000)
        self.clear_timer.timeout.connect(self.clear)

        engine.ready.connect(self.on_ready)
        engine.subtitle.connect(self.add_line)
        engine.failed.connect(self.on_failed)

        area = QApplication.primaryScreen().availableGeometry()
        self.setFixedWidth(area.width() * 6 // 10)
        self.set_font_size(self.font_size)
        self.show_text("Đang nạp model, mất khoảng 20 giây...")
        self.move(area.center().x() - self.width() // 2, area.bottom() - self.height() - 40)

    def _button(self, text, tip, on_click):
        button = QPushButton(text, toolTip=tip)
        button.clicked.connect(on_click)
        return button

    def show_text(self, text):
        self.label.setText(text)
        self.fit()

    def fit(self):
        """Chỉnh chiều cao theo chữ, giữ nguyên mép dưới."""
        bottom = self.y() + self.height()
        self.layout().activate()
        self.setFixedHeight(self.layout().heightForWidth(self.width()))
        self.move(self.x(), bottom - self.height())

    def add_line(self, text):
        self.lines.append(text)
        self.show_text("\n".join(self.lines))
        self.clear_timer.start()

    def clear(self):
        self.lines.clear()
        self.show_text("")

    def on_ready(self):
        self.power.setEnabled(True)
        self.toggle()

    def on_failed(self, message):
        self.engine.stop()
        self.power.setText("Bật")
        self.clear_timer.stop()
        self.lines.clear()
        self.show_text(f"Lỗi: {message}")

    def toggle(self):
        self.clear_timer.stop()
        self.lines.clear()
        if self.engine.stop_flag:
            self.engine.stop()
            self.power.setText("Bật")
            self.show_text("Đã tắt")
        else:
            self.engine.start()
            self.power.setText("Tắt")
            self.show_text("Đang nghe âm thanh máy tính...")
            self.clear_timer.start()

    def set_font_size(self, size):
        self.font_size = min(max(size, 12), 72)
        self.label.setStyleSheet(f"color:white;font-size:{self.font_size}px;font-weight:600")
        self.fit()

    def set_opacity(self, percent):
        self.opacity = percent
        self.update()

    def set_locked(self, locked):
        if self.lock_action.isChecked() != locked:
            self.lock_action.setChecked(locked)  # gọi lại chính hàm này
            return
        self.controls.setVisible(not locked)
        self.fit()
        self.setWindowFlag(Qt.WindowTransparentForInput, locked)
        self.show()  # đổi cờ cửa sổ làm nó bị ẩn
        if locked:
            self.tray.showMessage("Đã khóa thanh phụ đề", "Mở khóa bằng cách bấm chuột phải vào biểu tượng ở khay hệ thống.")

    def paintEvent(self, _):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 0, 0, self.opacity * 255 // 100))
        painter.drawRoundedRect(self.rect(), 10, 10)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_from = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        if self.drag_from is not None:
            self.move(event.globalPosition().toPoint() - self.drag_from)

    def mouseReleaseEvent(self, _):
        self.drag_from = None


def run(model, lang):
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    engine = Engine(model, lang)
    overlay = Overlay(engine)
    overlay.show()
    engine.load()
    app.exec()
    engine.stop()
    overlay.tray.hide()
    os._exit(0)  # không chờ luồng đang nạp model hoặc dịch dở
