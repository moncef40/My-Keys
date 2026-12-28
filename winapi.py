"""كل ما يخص ويندوز: الاختصارات العامة، روابط قائمة ابدأ، التطبيقات المثبتة."""
import ctypes
import os
import subprocess
import sys
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"

MOD_ALT, MOD_CTRL, MOD_SHIFT, MOD_WIN = 1, 2, 4, 8
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
APPS_PREFIX = "shell:AppsFolder\\"

if IS_WINDOWS:
    from ctypes import wintypes

    import pythoncom
    from win32com.client import Dispatch
    from win32com.shell import shell

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    shell32 = ctypes.WinDLL("shell32")

LINKS_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / \
    "Microsoft/Windows/Start Menu/Programs/Mafateeh"

_NAMED_KEYS = {
    0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x13: "Pause", 0x14: "CapsLock",
    0x20: "Space", 0x21: "PgUp", 0x22: "PgDn", 0x23: "End", 0x24: "Home",
    0x25: "←", 0x26: "↑", 0x27: "→", 0x28: "↓", 0x2C: "PrtSc", 0x2D: "Ins",
    0x2E: "Del", 0x6A: "Num *", 0x6B: "Num +", 0x6D: "Num -", 0x6E: "Num .",
    0x6F: "Num /", 0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-", 0xBE: ".",
    0xBF: "/", 0xC0: "`", 0xDB: "[", 0xDC: "\\", 0xDD: "]", 0xDE: "'",
}


def key_parts(mods, vk):
    """أسماء المفاتيح لعرضها، مثل ['Ctrl', 'Alt', 'K']."""
    parts = [name for bit, name in ((MOD_CTRL, "Ctrl"), (MOD_ALT, "Alt"),
                                    (MOD_SHIFT, "Shift"), (MOD_WIN, "Win")) if mods & bit]
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        parts.append(chr(vk))
    elif 0x60 <= vk <= 0x69:
        parts.append(f"Num {vk - 0x60}")
    elif 0x70 <= vk <= 0x87:
        parts.append(f"F{vk - 0x6F}")
    else:
        parts.append(_NAMED_KEYS.get(vk, f"Key {vk}"))
    return parts


def uses_start_menu(mods, vk):
    """هل يستطيع ويندوز إبقاء الاختصار فعالاً بعد إغلاق التطبيق؟"""
    if mods & MOD_WIN:
        return False
    return bool(mods & (MOD_CTRL | MOD_ALT)) or 0x70 <= vk <= 0x87


def register_hotkey(hotkey_id, mods, vk):
    if not IS_WINDOWS:
        return True
    return bool(user32.RegisterHotKey(None, hotkey_id, mods | MOD_NOREPEAT, vk))


def unregister_hotkey(hotkey_id):
    if IS_WINDOWS:
        user32.UnregisterHotKey(None, hotkey_id)


def link_path(mods, vk):
    # نفس تسمية النسخة السابقة، لتبقى الروابط القديمة صالحة
    return LINKS_DIR / f"Shortcut_{mods}_{vk}.lnk"


def _notify(path):
    for event in (0x00000002, 0x00002000):
        shell32.SHChangeNotify(event, 0x0005, ctypes.c_wchar_p(str(path)), None)


def create_link(mods, vk, target):
    if not IS_WINDOWS:
        return False
    try:
        LINKS_DIR.mkdir(parents=True, exist_ok=True)
        link = pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None,
                                          pythoncom.CLSCTX_INPROC_SERVER, shell.IID_IShellLink)
        if target.lower().startswith(APPS_PREFIX.lower()):
            link.SetPath(os.path.join(os.environ["WINDIR"], "explorer.exe"))
            link.SetArguments(f'"{target}"')
        else:
            link.SetPath(target)
            if os.path.exists(target):
                link.SetWorkingDirectory(os.path.dirname(target))
        flags = (1 if mods & MOD_SHIFT else 0) | (2 if mods & MOD_CTRL else 0) \
            | (4 if mods & MOD_ALT else 0)
        link.SetHotkey((flags << 8) | vk)
        link.SetDescription("Mafateeh system shortcut")
        path = link_path(mods, vk)
        link.QueryInterface(pythoncom.IID_IPersistFile).Save(str(path), 0)
        _notify(path)
        return True
    except Exception:
        return False


def remove_link(mods, vk):
    path = link_path(mods, vk)
    if IS_WINDOWS and path.exists():
        try:
            path.unlink()
            _notify(path)
        except OSError:
            pass


def installed_apps():
    """قائمة (الاسم، الهدف) لكل التطبيقات الظاهرة في ويندوز."""
    if not IS_WINDOWS:
        return []
    folder = Dispatch("Shell.Application").NameSpace("shell:AppsFolder")
    apps = {item.Path: item.Name for item in folder.Items() if item.Name and item.Path}
    return sorted(((n, APPS_PREFIX + p) for p, n in apps.items()), key=lambda a: a[0].lower())


def launch(target):
    if target.lower().startswith(APPS_PREFIX.lower()):
        subprocess.Popen(["explorer.exe", target])
    else:
        folder = os.path.dirname(target)
        os.startfile(target, cwd=folder if os.path.isdir(folder) else None)
