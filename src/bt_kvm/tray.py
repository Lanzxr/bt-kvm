"""System tray icon and menu for bt-kvm with multi-device selector."""

from __future__ import annotations

import ctypes
import os
from pathlib import Path
import socket
from typing import Callable

from PIL import Image, ImageDraw
import pystray

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.GetKeyboardLayout.argtypes = [ctypes.c_ulong]
_user32.GetKeyboardLayout.restype = ctypes.c_void_p
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.GetUserDefaultUILanguage.argtypes = []
_kernel32.GetUserDefaultUILanguage.restype = ctypes.c_ushort


def _shortcut_key_label(layout_id: int) -> str:
    """Return the unshifted key label for the layout's key above Tab."""
    primary_language_id = layout_id & 0x3FF
    return "^" if primary_language_id == 0x07 else "`"


def _active_shortcut_key_label() -> str:
    """Detect the current thread's active Windows keyboard layout."""
    layout = _user32.GetKeyboardLayout(0)
    if not layout:
        return "`"
    return _shortcut_key_label(layout & 0xFFFF)


def _language_for_windows_ui_language(language_id: int) -> str:
    """Choose Chinese for a Chinese Windows UI language, English otherwise."""
    return "zh" if language_id & 0x3FF == 0x04 else "en"


def _active_ui_language() -> str:
    """Detect the current user's preferred Windows UI language."""
    return _language_for_windows_ui_language(_kernel32.GetUserDefaultUILanguage())


_UI_TEXT = {
    "en": {
        "title_prefix": "Bluetooth keyboard/mouse",
        "advertising_as": "Advertising as: {name}",
        "phone_mode": "Phone mode",
        "pc_mode": "PC mode",
        "target": "Target: {name}",
        "connected_count": "{count} connected",
        "no_devices": "No devices connected",
        "no_bluetooth_devices": "(No Bluetooth devices connected)",
        "unknown_device": "Bluetooth device ({id})",
        "toggle_mode": "Toggle PC / phone mode (Alt + {key})",
        "select_device": "Select target device (Alt+Shift + {key})",
        "refresh_advertisement": "Refresh Bluetooth advertisement",
        "start_with_windows": "Start with Windows",
        "open_log_folder": "Open log folder",
        "exit": "Exit",
        "language": "Language / 语言",
        "english": "English",
        "chinese": "简体中文",
    },
    "zh": {
        "title_prefix": "蓝牙键鼠",
        "advertising_as": "广播名称：{name}",
        "phone_mode": "手机模式",
        "pc_mode": "电脑模式",
        "target": "目标：{name}",
        "connected_count": "共{count}台",
        "no_devices": "未连接设备",
        "no_bluetooth_devices": "(暂无已连接蓝牙设备)",
        "unknown_device": "蓝牙设备 ({id})",
        "toggle_mode": "切换电脑 / 手机模式 (Alt + {key})",
        "select_device": "选择控制设备 (Alt+Shift + {key})",
        "refresh_advertisement": "刷新蓝牙广播",
        "start_with_windows": "开机自动启动",
        "open_log_folder": "打开日志目录",
        "exit": "退出",
        "language": "Language / 语言",
        "english": "English",
        "chinese": "简体中文",
    },
}


def _make_icon(fill_color: str, ring_color: str) -> Image.Image:
    """Render a clean 64x64 circular status badge for the system tray."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((4, 4, 60, 60), fill=ring_color)
    draw.ellipse((10, 10, 54, 54), fill=fill_color)
    draw.line([(32, 16), (32, 48)], fill="#FFFFFF", width=4)
    draw.line([(32, 16), (44, 26), (22, 38)], fill="#FFFFFF", width=3)
    draw.line([(22, 26), (44, 38), (32, 48)], fill="#FFFFFF", width=3)
    return img


class TrayController:
    """Manages the Windows system tray icon and context menu."""

    def __init__(
        self,
        log_dir: Path,
        on_toggle_mode: Callable[[], None],
        on_select_device: Callable[[str], None],
        on_refresh_adv: Callable[[], None],
        is_autostart: Callable[[], bool],
        on_toggle_autostart: Callable[[bool], None],
        on_exit: Callable[[], None],
    ) -> None:
        self._log_dir = log_dir
        self._on_toggle_mode = on_toggle_mode
        self._on_select_device = on_select_device
        self._on_refresh_adv = on_refresh_adv
        self._is_autostart = is_autostart
        self._on_toggle_autostart = on_toggle_autostart
        self._on_exit = on_exit

        self._shortcut_key = _active_shortcut_key_label()
        self._advertised_name = socket.gethostname()
        self._language = _active_ui_language()
        self._phone_mode = False
        # [(device_id, name, is_active), ...]
        self._devices: list[tuple[str, str, bool]] = []

        self._icons = {
            "pc_disconnected": _make_icon("#4B5563", "#9CA3AF"),   # Gray
            "pc_connected": _make_icon("#16A34A", "#86EFAC"),      # Green
            "phone": _make_icon("#2563EB", "#93C5FD"),             # Blue
        }

        self._icon = pystray.Icon(
            name="bt-kvm",
            icon=self._icons["pc_disconnected"],
            title=self._build_title(),
            menu=self._build_menu(),
        )

    def _active_device_name(self) -> str | None:
        for _, name, is_active in self._devices:
            if is_active:
                return self._display_device_name(name)
        return None

    def _display_device_name(self, name: str) -> str:
        prefix = "Bluetooth device ("
        if name.startswith(prefix) and name.endswith(")"):
            return self._text("unknown_device").format(id=name[len(prefix):-1])
        return name

    def _build_title(self) -> str:
        mode_str = self._text("phone_mode" if self._phone_mode else "pc_mode")
        active_name = self._active_device_name()
        if active_name:
            conn_str = (
                f"{self._text('target').format(name=active_name)} "
                f"({self._text('connected_count').format(count=len(self._devices))})"
            )
        else:
            conn_str = self._text("no_devices")
        advertising_as = self._text("advertising_as").format(name=self._advertised_name)
        return f"{self._text('title_prefix')} | {advertising_as} | {mode_str} | {conn_str}"[:127]

    def _text(self, key: str) -> str:
        return _UI_TEXT[self._language][key]

    def _menu_text(self, key: str):
        return lambda item: self._text(key)

    def _hotkey_menu_text(self, key: str):
        return lambda item: self._text(key).format(key=self._shortcut_key)

    def _build_device_items(self):
        if not self._devices:
            yield pystray.MenuItem(self._text("no_bluetooth_devices"), None, enabled=False)
            return
        for dev_id, name, is_active in self._devices:
            def _make_handler(target_id: str):
                return lambda icon, item: self._on_select_device(target_id)

            def _make_checked(active: bool):
                return lambda item: active

            yield pystray.MenuItem(
                lambda item, device_name=name: self._display_device_name(device_name),
                _make_handler(dev_id),
                checked=_make_checked(is_active),
                radio=True,
            )

    def _build_menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem(lambda item: self._build_title(), None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                self._hotkey_menu_text("toggle_mode"),
                self._handle_toggle,
            ),
            pystray.MenuItem(
                self._hotkey_menu_text("select_device"),
                pystray.Menu(self._build_device_items),
            ),
            pystray.MenuItem(
                self._menu_text("refresh_advertisement"), self._handle_refresh_adv
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                self._menu_text("start_with_windows"),
                self._handle_toggle_autostart,
                checked=lambda item: self._is_autostart(),
            ),
            pystray.MenuItem(self._menu_text("open_log_folder"), self._handle_open_logs),
            pystray.MenuItem(
                self._menu_text("language"),
                pystray.Menu(self._build_language_items),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(self._menu_text("exit"), self._handle_exit),
        )

    def _build_language_items(self):
        yield pystray.MenuItem(
            self._menu_text("english"),
            lambda icon, item: self._set_language("en"),
            checked=lambda item: self._language == "en",
            radio=True,
        )
        yield pystray.MenuItem(
            self._menu_text("chinese"),
            lambda icon, item: self._set_language("zh"),
            checked=lambda item: self._language == "zh",
            radio=True,
        )

    def _set_language(self, language: str) -> None:
        if language not in _UI_TEXT:
            raise ValueError(f"Unsupported language: {language}")
        self._language = language
        self._refresh()

    def _refresh(self) -> None:
        if self._phone_mode:
            self._icon.icon = self._icons["phone"]
        elif self._devices:
            self._icon.icon = self._icons["pc_connected"]
        else:
            self._icon.icon = self._icons["pc_disconnected"]
        self._icon.title = self._build_title()
        self._icon.update_menu()

    def set_phone_mode(self, enabled: bool) -> None:
        self._phone_mode = enabled
        self._refresh()

    def set_devices(self, devices: list[tuple[str, str, bool]]) -> None:
        self._devices = list(devices)
        self._refresh()

    def _handle_toggle(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        self._on_toggle_mode()

    def _handle_refresh_adv(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        self._on_refresh_adv()

    def _handle_toggle_autostart(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        self._on_toggle_autostart(not self._is_autostart())
        self._icon.update_menu()

    def _handle_open_logs(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        try:
            os.startfile(str(self._log_dir))
        except Exception:
            pass

    def _handle_exit(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        self._icon.stop()
        self._on_exit()

    def run(self) -> None:
        """Run the tray icon event loop (blocking on main thread)."""
        self._icon.run()

    def stop(self) -> None:
        try:
            self._icon.stop()
        except Exception:
            pass
