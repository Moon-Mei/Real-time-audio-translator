"""Hotkeys that work while another app is in front (Windows RegisterHotKey)."""
import ctypes
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter

WM_HOTKEY = 0x0312
MODIFIERS = 0x0002 | 0x0004 | 0x4000  # Ctrl + Shift, holding the key does not repeat


class Hotkeys(QAbstractNativeEventFilter):
    def __init__(self, actions):
        """actions: {"F8": function, ...}. Keys already used by another app end up in self.taken."""
        super().__init__()
        self.actions, self.taken = {}, []
        for key, action in actions.items():
            code = 0x6F + int(key[1:])  # VK_F1 = 0x70
            if ctypes.windll.user32.RegisterHotKey(None, code, MODIFIERS, code):
                self.actions[code] = action
            else:
                self.taken.append(f"Ctrl+Shift+{key}")

    def nativeEventFilter(self, _, message):
        msg = wintypes.MSG.from_address(int(message))
        if msg.message == WM_HOTKEY and msg.wParam in self.actions:
            self.actions[msg.wParam]()
            return True, 0
        return False, 0
