"""Luồng 3: thanh phụ đề nổi, và phần nối nó với thu âm và dịch."""
import os
import queue
import threading
import time
from collections import deque
from pathlib import Path

from PySide6.QtCore import QLockFile, QObject, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter
from PySide6.QtWidgets import (
    QApplication, QComboBox, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QMenu, QMessageBox,
    QPlainTextEdit, QPushButton, QSlider, QSystemTrayIcon, QVBoxLayout, QWidget,
)

import model
import settings
from audio import listen
from hotkeys import Hotkeys
from translate import Translator

LANGUAGES = {
    "Japanese": "ja", "Korean": "ko", "Chinese": "zh", "Spanish": "es", "Portuguese": "pt",
    "French": "fr", "German": "de", "Italian": "it", "Russian": "ru", "Indonesian": "id",
    "Thai": "th", "Vietnamese": "vi",
}


class Engine(QObject):
    """Chạy thu âm và dịch ở luồng riêng, báo kết quả về giao diện bằng signal."""
    need_model = Signal()
    downloading = Signal(int)
    loading = Signal()
    ready = Signal()
    subtitle = Signal(str)
    failed = Signal(str)

    def __init__(self, lang, model_dir=None):
        super().__init__()
        self.lang, self.model_dir = lang, model_dir
        self.q = queue.Queue(maxsize=3)
        self.stop_flag = None  # None: đang tắt

    def load(self, allow_download=False):
        threading.Thread(target=self._run, args=(allow_download,), daemon=True).start()

    def start(self):
        self.stop_flag = threading.Event()
        threading.Thread(target=listen, args=(self.q, self.stop_flag), daemon=True).start()

    def stop(self):
        if self.stop_flag:
            self.stop_flag.set()
        self.stop_flag = None

    def _run(self, allow_download):
        try:
            Translator.check_gpu()  # trước khi bắt người dùng tải 3 GB
            folder = self.model_dir or model.find()
            if not folder:
                if not allow_download:
                    self.need_model.emit()
                    return
                self.downloading.emit(0)
                folder = model.download(self.downloading.emit)
            self.loading.emit()
            translate = Translator(folder)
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
                _, text = translate(audio, self.lang)
                if text and not stop_flag.is_set():  # đã tắt thì bỏ câu đang dịch dở
                    self.subtitle.emit(text)
            except Exception as e:
                self.failed.emit(str(e))


class Overlay(QWidget):
    def __init__(self, engine, saved):
        super().__init__()
        self.engine = engine
        self.font_size, self.opacity = saved["font_size"], min(max(saved["opacity"], 5), 100)
        self.lines = deque(maxlen=2)  # hai câu gần nhất, để kịp đọc khi nói nhanh
        self.drag_from = None
        self.is_ready = self.offered = False  # offered: người dùng đã được hỏi về việc tải 3 GB

        self.setWindowTitle("Real-time Audio Translator")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.label = QLabel(alignment=Qt.AlignCenter, wordWrap=True)
        self.label.setTextFormat(Qt.PlainText)
        shadow = QGraphicsDropShadowEffect(blurRadius=6, color=QColor("black"))
        shadow.setOffset(0, 0)
        self.label.setGraphicsEffect(shadow)  # đọc được cả khi nền gần trong suốt

        self.power = self._button("Start", "Start or stop translating (Ctrl+Shift+F8)", self.on_power)
        self.power.setEnabled(False)

        self.language = QComboBox(toolTip="Main spoken language. English is always understood too.")
        self.language.setAccessibleName("Main spoken language")
        for name, code in LANGUAGES.items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(max(0, self.language.findData(saved["lang"])))
        self.language.currentIndexChanged.connect(self.set_language)
        self.set_language()

        slider = QSlider(Qt.Horizontal, minimum=5, maximum=100, value=self.opacity)
        slider.setMaximumWidth(120)
        slider.setToolTip("Background opacity")
        slider.setAccessibleName("Background opacity")
        slider.valueChanged.connect(self.set_opacity)

        self.controls = QWidget()
        row = QHBoxLayout(self.controls)
        row.setContentsMargins(0, 0, 0, 0)
        for w in (
            self.power,
            self.language,
            self._button("A−", "Smaller text", lambda: self.set_font_size(self.font_size - 2)),
            self._button("A+", "Larger text", lambda: self.set_font_size(self.font_size + 2)),
            slider,
            self._button("History", "Show earlier lines", self.show_history),
            self._button("Lock", "Hide buttons and let clicks pass through (Ctrl+Shift+F10)", lambda: self.set_locked(True)),
            self._button("Quit", "Close the app", QApplication.quit),
        ):
            row.addWidget(w)
        row.insertStretch(5)
        self.controls.setStyleSheet(
            "QPushButton,QComboBox{color:white;background:#444;border:1px solid #777;border-radius:4px;padding:4px 10px}"
            "QPushButton:hover,QPushButton:focus,QComboBox:hover,QComboBox:focus{background:#666}"
            "QPushButton:disabled{color:#999}"
            "QComboBox QAbstractItemView{color:white;background:#333}")

        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        layout.addWidget(self.controls)

        self.history = QPlainTextEdit(readOnly=True, maximumBlockCount=1000)  # chỉ nằm trong bộ nhớ
        self.history.setWindowTitle("Subtitle history")
        self.history.setPlaceholderText("Translated lines will appear here.")
        self.history.resize(560, 420)

        self.lock_action = QAction("Lock subtitle bar", self, checkable=True)
        self.lock_action.toggled.connect(self.set_locked)
        menu = QMenu(self)
        menu.addAction("Show or hide subtitle bar", self.toggle_visible)
        menu.addAction(self.lock_action)
        menu.addAction("History", self.show_history)
        menu.addSeparator()
        menu.addAction("Quit", QApplication.quit)
        self.tray = QSystemTrayIcon(QIcon(str(Path(__file__).parent / "packaging" / "icon.ico")), self)
        self.tray.setToolTip("Real-time Audio Translator")
        self.tray.setContextMenu(menu)
        self.tray.show()

        self.clear_timer = QTimer(self, singleShot=True, interval=8000)
        self.clear_timer.timeout.connect(self.clear)

        engine.need_model.connect(self.on_need_model)
        engine.downloading.connect(self.on_downloading)
        engine.loading.connect(lambda: self.show_text("Loading the speech model, about 20 seconds..."))
        engine.ready.connect(self.on_ready)
        engine.subtitle.connect(self.add_line)
        engine.failed.connect(self.on_failed)

        area = QApplication.primaryScreen().availableGeometry()
        self.setFixedWidth(max(area.width() * 6 // 10, 680))
        self.set_font_size(self.font_size)
        self.show_text("Starting...")
        x, bottom = area.center().x() - self.width() // 2, area.bottom() - 40
        if saved["x"] is not None and saved["bottom"] is not None:
            # Bỏ qua vị trí cũ nếu nó nằm ở màn hình đã rút ra.
            if QApplication.screenAt(QPoint(saved["x"] + self.width() // 2, saved["bottom"] - 20)):
                x, bottom = saved["x"], saved["bottom"]
        self.move(x, bottom - self.height())

    def values(self):
        """Những gì cần lưu khi đóng app."""
        return {"font_size": self.font_size, "opacity": self.opacity, "lang": self.engine.lang,
                "x": self.x(), "bottom": self.y() + self.height()}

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
        self.history.appendPlainText(f"[{time.strftime('%H:%M:%S')}] {text}")
        self.clear_timer.start()

    def clear(self):
        self.lines.clear()
        self.show_text("")

    def message(self, text):
        """Hiện thông báo của app thay cho phụ đề."""
        self.clear_timer.stop()
        self.lines.clear()
        self.show_text(text)

    def on_need_model(self):
        self.offered = True
        self.power.setText("Download")
        self.power.setEnabled(True)
        self.message("The speech model is not on this PC yet. Press Download to get it (3.1 GB, one time only).")

    def on_downloading(self, percent):
        self.message(f"Downloading the speech model: {percent}%")

    def on_ready(self):
        self.is_ready = True
        self.power.setEnabled(True)
        self.toggle()

    def on_failed(self, message):
        self.engine.stop()
        self.power.setText("Start" if self.is_ready else "Retry")
        self.power.setEnabled(True)
        self.message(f"Error: {message}")

    def on_power(self):
        if self.is_ready:
            self.toggle()
        elif self.power.isEnabled():
            self.power.setEnabled(False)
            self.engine.load(allow_download=self.power.text() == "Download" or self.offered)

    def toggle(self):
        if self.engine.stop_flag:
            self.engine.stop()
            self.power.setText("Start")
            self.message("Stopped")
        else:
            self.engine.start()
            self.power.setText("Stop")
            self.message("Listening to this PC's audio...")
            self.clear_timer.start()

    def toggle_visible(self):
        self.setVisible(not self.isVisible())

    def show_history(self):
        self.history.show()
        self.history.raise_()
        self.history.activateWindow()

    def set_language(self):
        self.engine.lang = self.language.currentData()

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
            self.tray.showMessage("Subtitle bar locked", "Press Ctrl+Shift+F10 or use this tray icon to unlock it.")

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


def run(model_dir=None, lang=None):
    app = QApplication([])
    app.setWindowIcon(QIcon(str(Path(__file__).parent / "packaging" / "icon.ico")))
    app.setQuitOnLastWindowClosed(False)
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(settings.DATA_DIR / "app.lock"))
    lock.setStaleLockTime(0)  # chỉ coi là cũ khi app kia đã chết
    if not lock.tryLock(100):
        QMessageBox.information(None, "Real-time Audio Translator", "The app is already running. Look for its icon in the system tray.")
        return
    saved = settings.load()
    engine = Engine(lang or saved["lang"], model_dir)
    overlay = Overlay(engine, {**saved, "lang": engine.lang})
    overlay.show()
    hotkeys = Hotkeys({
        "F8": overlay.on_power,
        "F9": overlay.toggle_visible,
        "F10": lambda: overlay.set_locked(not overlay.lock_action.isChecked()),
    })
    app.installNativeEventFilter(hotkeys)
    if hotkeys.taken:
        overlay.tray.showMessage("Some hotkeys are unavailable", "Used by another app: " + ", ".join(hotkeys.taken))
    engine.load()
    app.exec()
    engine.stop()
    overlay.tray.hide()
    try:
        settings.save(overlay.values())
    finally:
        lock.unlock()
        os._exit(0)  # không chờ luồng đang nạp model hoặc dịch dở
