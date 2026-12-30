"""مفاتيحي: افتح تطبيقاتك وملفاتك باختصارات لوحة مفاتيح عامة."""
import ctypes
import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import QAbstractNativeEventFilter, QEvent, QFileInfo, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QFileDialog, QFileIconProvider, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox,
    QPushButton, QScrollArea, QSystemTrayIcon, QVBoxLayout, QWidget,
)

import winapi
from strings import TEXTS

LANGUAGES = {"ar": "العربية", "en": "English", "fr": "Français",
             "es": "Español", "ru": "Русский", "zh": "中文"}

PALETTES = {
    "light": dict(bg="#F2F5FA", surface="#FFFFFF", ink="#17233E", muted="#66748D",
                  line="#DDE4EF", accent="#2867E8", accent_hi="#3F7CFF", on_accent="#FFFFFF",
                  key="#F5F8FD", key_edge="#C9D4E5", danger="#C83D56",
                  hero_a="#182B63", hero_b="#2D56B8", hero_muted="#D7E2FF"),
    "dark": dict(bg="#0D1221", surface="#171E30", ink="#F0F3FA", muted="#A0ACC3",
                 line="#29344A", accent="#4280FF", accent_hi="#6395FF", on_accent="#FFFFFF",
                 key="#202A3E", key_edge="#35445E", danger="#FF758B",
                 hero_a="#172448", hero_b="#244277", hero_muted="#C1D0EF"),
}

STYLE = """
* {{ font-family: "Segoe UI", "Noto Sans Arabic", sans-serif; font-size: 14px; color: {ink}; }}
QMainWindow, QDialog, #root {{ background: {bg}; }}
QLabel {{ background: transparent; }}
#hero {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {hero_a}, stop:1 {hero_b}); border-radius: 22px; }}
#brand {{ color: #FFFFFF; font-size: 30px; font-weight: 700; }}
#hero #muted {{ color: {hero_muted}; }}
#muted {{ color: {muted}; }}
#note {{ color: {muted}; font-size: 13px; }}
#heading {{ font-size: 20px; font-weight: 600; }}
QLineEdit, QComboBox {{ background: {surface}; border: 1px solid {line}; border-radius: 10px;
    padding: 10px 13px; selection-background-color: {accent}; selection-color: {on_accent}; }}
QLineEdit {{ min-height: 25px; }}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {accent}; padding: 9px 12px; }}
QComboBox {{ min-width: 112px; }}
QComboBox::drop-down {{ border: none; width: 28px; }}
QComboBox QAbstractItemView {{ background: {surface}; border: 1px solid {line};
    selection-background-color: {accent}; selection-color: {on_accent}; }}
QPushButton {{ background: {surface}; border: 1px solid {line}; border-radius: 11px; padding: 10px 17px; }}
QPushButton:hover, QPushButton:focus {{ border-color: {accent}; }}
QPushButton#primary {{ background: {accent}; border: 1px solid {accent}; color: {on_accent}; font-weight: 650; }}
QPushButton#primary:hover, QPushButton#primary:focus {{ background: {accent_hi}; border-color: {accent_hi}; }}
QPushButton#remove {{ background: transparent; border: 1px solid transparent; color: {muted}; }}
QPushButton#remove:hover, QPushButton#remove:focus {{ color: {danger}; border-color: {danger}; }}
QScrollArea, #cards {{ background: transparent; border: none; }}
#card {{ background: {surface}; border: 1px solid {line}; border-radius: 17px; }}
#card:hover, #card:focus {{ background: {surface}; border: 1px solid {accent}; }}
#cardName {{ font-size: 16px; font-weight: 600; }}
#emptyState {{ background: {surface}; border: 1px solid {line}; border-radius: 20px; }}
#keycap {{ background: {key}; border: 1px solid {key_edge}; border-bottom: 4px solid {key_edge};
    border-radius: 8px; padding: 6px 12px; font-weight: 700; }}
#count {{ background: {surface}; border: 1px solid {line}; border-radius: 10px; padding: 9px 13px; color: {muted}; font-weight: 600; }}
#statusBar {{ background: {surface}; border: 1px solid {line}; border-radius: 12px; }}
#statusDot {{ color: {accent}; font-size: 17px; font-weight: 700; }}
#titleBar {{ background: transparent; }}
#windowCaption {{ color: {muted}; font-size: 12px; font-weight: 600; }}
QPushButton#windowControl, QPushButton#windowClose {{ background: transparent; border: none;
    border-radius: 8px; padding: 0; color: {muted}; font-size: 18px; font-weight: 500; }}
QPushButton#windowControl:hover {{ background: {surface}; color: {ink}; }}
QPushButton#windowClose:hover {{ background: {danger}; color: #FFFFFF; }}
QListWidget {{ background: {surface}; border: 1px solid {line}; border-radius: 12px; padding: 6px; }}
QListWidget::item {{ padding: 9px; border-radius: 8px; }}
QListWidget::item:selected {{ background: {accent}; color: {on_accent}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {line}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""


class Store:
    """الإعدادات، بنفس ملفات النسخة السابقة."""

    def __init__(self):
        self.dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local/share"))) / "Mafateeh"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.lang = self._setting("language.txt", "ar", LANGUAGES)
        self.theme = self._setting("theme.txt", "light", PALETTES)
        self.items = self._load()

    def _setting(self, name, default, allowed):
        try:
            value = (self.dir / name).read_text("utf-8-sig").strip().lower()
        except (OSError, UnicodeError):
            return default
        return value if value in allowed else default

    def set(self, name, value):
        (self.dir / f"{name}.txt").write_text(value, "utf-8")

    def _load(self):
        path = self.dir / "shortcuts.json"
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text("utf-8-sig") or "[]")
            data = [data] if isinstance(data, dict) else data  # PowerShell يحفظ العنصر الوحيد ككائن
            return [{"Name": str(x["Name"]), "Path": str(x["Path"]),
                     "Mods": int(x["Mods"]), "Key": int(x["Key"])} for x in data]
        except (ValueError, KeyError, TypeError, OSError):
            path.replace(path.with_suffix(".damaged.json"))  # لا نكتب فوق ملف تالف
            return []

    def save(self):
        temp = self.dir / "shortcuts.tmp"
        temp.write_text(json.dumps(self.items, ensure_ascii=False, indent=2), "utf-8")
        temp.replace(self.dir / "shortcuts.json")


class Hotkeys(QAbstractNativeEventFilter):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.active = {}
        self.next_id = 1

    def nativeEventFilter(self, event_type, message):
        if winapi.IS_WINDOWS and bytes(event_type) == b"windows_generic_MSG":
            msg = ctypes.wintypes.MSG.from_address(int(message))
            if msg.message == winapi.WM_HOTKEY and msg.wParam in self.active:
                target = self.active[msg.wParam]
                QTimer.singleShot(0, lambda: self.callback(target))
                return True, 0
        return False, 0

    def add(self, item):
        hotkey_id, self.next_id = self.next_id, self.next_id + 1
        if not winapi.register_hotkey(hotkey_id, item["Mods"], item["Key"]):
            return False
        self.active[hotkey_id] = item["Path"]
        return True

    def clear(self):
        for hotkey_id in self.active:
            winapi.unregister_hotkey(hotkey_id)
        self.active.clear()

    def activate(self, items):
        self.clear()
        for item in items:
            mods, vk = item["Mods"], item["Key"]
            if winapi.uses_start_menu(mods, vk):
                if winapi.link_path(mods, vk).exists() or winapi.create_link(mods, vk, item["Path"]):
                    continue
            self.add(item)


def app_icon():
    """تحميل أيقونة التطبيق المرفقة، مع رسم بديل أثناء التطوير."""
    asset_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    icon_path = asset_root / "app.ico"
    if icon_path.exists():
        return QIcon(str(icon_path))
    pix = QPixmap(128, 128)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#1B348F"))
    p.drawRoundedRect(QRectF(8, 14, 112, 108), 26, 26)
    p.setBrush(QColor("#2B50D8"))
    p.drawRoundedRect(QRectF(8, 6, 112, 100), 26, 26)
    p.setPen(QPen(QColor("#FFFFFF")))
    font = QFont("Segoe UI")
    font.setPixelSize(68)
    font.setBold(True)
    p.setFont(font)
    p.drawText(QRectF(8, 6, 112, 96), Qt.AlignCenter, "م")
    p.end()
    return QIcon(pix)


def target_icon(name, path):
    """أيقونة الملف نفسه، أو أول حرف من الاسم إن تعذرت."""
    if os.path.exists(path):
        icon = QFileIconProvider().icon(QFileInfo(path))
        if not icon.isNull():
            return icon.pixmap(46, 46)
    pix = QPixmap(92, 92)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor.fromHsv(sum(map(ord, name)) % 360, 130, 165))
    p.drawRoundedRect(0, 0, 92, 92, 22, 22)
    p.setPen(QColor("white"))
    font = QFont("Segoe UI")
    font.setPixelSize(42)
    font.setBold(True)
    p.setFont(font)
    p.drawText(pix.rect(), Qt.AlignCenter, name[:1].upper())
    p.end()
    return pix.scaled(46, 46, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def label(text, object_name=""):
    widget = QLabel(text)
    widget.setObjectName(object_name)
    widget.setTextFormat(Qt.PlainText)
    return widget


def button(text, slot, object_name=""):
    widget = QPushButton(text)
    widget.setObjectName(object_name)
    widget.setCursor(Qt.PointingHandCursor)
    widget.setAutoDefault(False)
    widget.clicked.connect(lambda _=False: slot())
    return widget


def keycaps(mods, vk):
    box = QWidget()
    box.setLayoutDirection(Qt.LeftToRight)  # ترتيب المفاتيح لا ينعكس في العربية
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(6)
    for part in winapi.key_parts(mods, vk):
        row.addWidget(label(part, "keycap"), alignment=Qt.AlignVCenter)
    return box


class Elided(QLabel):
    """سطر مسار يُختصر من الوسط عند ضيق المكان."""

    def __init__(self, text):
        super().__init__()
        self.full = text
        self.setObjectName("note")
        self.setToolTip(text)
        self.setMinimumWidth(60)
        self.setText(text)

    def minimumSizeHint(self):
        return QSize(60, super().minimumSizeHint().height())

    def paintEvent(self, _):
        p = QPainter(self)
        p.setPen(self.palette().color(self.foregroundRole()))
        text = self.fontMetrics().elidedText(self.full, Qt.ElideMiddle, self.width())
        align = Qt.AlignRight if self.layoutDirection() == Qt.RightToLeft else Qt.AlignLeft
        p.drawText(self.rect(), Qt.AlignAbsolute | align | Qt.AlignVCenter, text)


class TitleBar(QFrame):
    """شريط عنوان مدمج مع ألوان التطبيق وأزرار نافذة ويندوز."""

    def __init__(self, window, t):
        super().__init__(window)
        self.window_ = window
        self.setObjectName("titleBar")
        self.setFixedHeight(38)
        self.setLayoutDirection(Qt.LeftToRight)

        row = QHBoxLayout(self)
        row.setContentsMargins(6, 0, 12, 0)
        row.setSpacing(8)

        icon = QLabel()
        icon.setPixmap(app_icon().pixmap(22, 22))
        icon.setFixedSize(24, 24)
        row.addWidget(icon, alignment=Qt.AlignVCenter)
        self.caption = label(window.windowTitle(), "windowCaption")
        row.addWidget(self.caption, alignment=Qt.AlignVCenter)
        row.addStretch(1)

        controls = (
            ("−", "window_minimize", window.showMinimized, "windowControl"),
            ("□", "window_maximize", self.toggle_maximize, "windowControl"),
            ("×", "window_close", window.close, "windowClose"),
        )
        self.buttons = []
        for glyph, key, action, object_name in controls:
            control = QPushButton(glyph)
            control.setObjectName(object_name)
            control.setFixedSize(36, 30)
            control.setCursor(Qt.PointingHandCursor)
            control.setToolTip(t(key))
            control.setAccessibleName(t(key))
            control.setAutoDefault(False)
            control.clicked.connect(action)
            row.addWidget(control)
            self.buttons.append(control)
        self.maximize_button = self.buttons[1]

        self.drag_widgets = (self, icon, self.caption)
        for widget in self.drag_widgets:
            widget.installEventFilter(window)

    def toggle_maximize(self):
        if self.window_.isMaximized():
            self.window_.showNormal()
        else:
            self.window_.showMaximized()
        self.update_state()

    def update_state(self):
        maximized = self.window_.isMaximized()
        self.maximize_button.setText("❐" if maximized else "□")
        key = "window_restore" if maximized else "window_maximize"
        self.maximize_button.setToolTip(self.window_.t(key))
        self.maximize_button.setAccessibleName(self.window_.t(key))


class Card(QFrame):
    def __init__(self, item, t, on_open, on_remove):
        super().__init__()
        self.setObjectName("card")
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumHeight(88)
        self.on_open, self.on_remove = lambda: on_open(item["Path"]), lambda: on_remove(item)
        row = QHBoxLayout(self)
        row.setContentsMargins(20, 15, 16, 15)
        row.setSpacing(16)
        icon = QLabel()
        icon.setPixmap(target_icon(item["Name"], item["Path"]))
        icon.setFixedSize(46, 46)
        row.addWidget(icon)
        text = QVBoxLayout()
        text.setSpacing(2)
        title = label(item["Name"], "cardName")
        side = Qt.AlignRight if QApplication.layoutDirection() == Qt.RightToLeft else Qt.AlignLeft
        title.setAlignment(Qt.AlignAbsolute | side | Qt.AlignVCenter)  # محاذاة موحدة مهما كانت لغة الاسم
        text.addWidget(title)
        text.addWidget(Elided(item["Path"]))
        row.addLayout(text, 1)
        row.addWidget(keycaps(item["Mods"], item["Key"]))
        row.addWidget(button(t("remove"), self.on_remove, "remove"))

    def mouseDoubleClickEvent(self, _):
        self.on_open()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.on_open()
        elif event.key() == Qt.Key_Delete:
            self.on_remove()
        else:
            super().keyPressEvent(event)


class Recorder(QPushButton):
    """زر يلتقط التركيبة التالية من لوحة المفاتيح."""

    captured = Signal(int, int)

    def __init__(self, t):
        super().__init__(t("record"))
        self.t = t
        self.recording = False
        self.setAutoDefault(False)
        self.clicked.connect(self.start)

    def start(self):
        self.recording = True
        self.setText(self.t("waiting"))
        self.grabKeyboard()

    def stop(self, text):
        self.recording = False
        self.releaseKeyboard()
        self.setText(self.t(text))

    def event(self, e):
        if self.recording and e.type() == e.Type.ShortcutOverride:
            e.accept()
            return True
        if self.recording and e.type() == e.Type.KeyPress:
            vk = e.nativeVirtualKey()
            if vk in (0, 0x10, 0x11, 0x12, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5):
                return True
            pressed = e.modifiers()
            mods = sum(bit for flag, bit in (
                (Qt.ControlModifier, winapi.MOD_CTRL), (Qt.AltModifier, winapi.MOD_ALT),
                (Qt.ShiftModifier, winapi.MOD_SHIFT), (Qt.MetaModifier, winapi.MOD_WIN)) if pressed & flag)
            if vk == 0x1B and not mods:
                self.stop("record")
            else:
                self.stop("change")
                self.captured.emit(mods, vk)
            return True
        return super().event(e)


class AppPicker(QDialog):
    def __init__(self, parent, t, apps):
        super().__init__(parent)
        self.setWindowTitle(t("chooseApp"))
        self.resize(460, 520)
        layout = QVBoxLayout(self)
        self.search = QLineEdit(placeholderText=t("search"))
        self.list = QListWidget()
        for name, target in apps:
            entry = QListWidgetItem(name)
            entry.setData(Qt.UserRole, target)
            self.list.addItem(entry)
        self.search.textChanged.connect(self.filter)
        self.search.returnPressed.connect(self.pick_first)
        self.list.itemActivated.connect(lambda _: self.accept())
        layout.addWidget(self.search)
        layout.addWidget(self.list)

    def filter(self, text):
        for i in range(self.list.count()):
            entry = self.list.item(i)
            entry.setHidden(text.casefold() not in entry.text().casefold())

    def pick_first(self):
        for i in range(self.list.count()):
            if not self.list.item(i).isHidden():
                self.list.setCurrentRow(i)
                return self.accept()

    def choice(self):
        entry = self.list.currentItem()
        return entry.text(), entry.data(Qt.UserRole)


class AddDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window_, self.t = window, window.t
        t = self.t
        self.mods = self.vk = 0
        self.setWindowTitle(t("addTitle"))
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(8)
        layout.addWidget(label(t("addTitle"), "heading"))
        layout.addSpacing(8)

        layout.addWidget(label(t("target"), "muted"))
        self.path = QLineEdit()
        layout.addWidget(self.path)
        row = QHBoxLayout()
        row.addWidget(button(t("apps"), self.pick_app))
        row.addWidget(button(t("browse"), self.browse))
        row.addStretch()
        layout.addLayout(row)
        layout.addSpacing(8)

        layout.addWidget(label(t("name"), "muted"))
        self.name = QLineEdit()
        layout.addWidget(self.name)
        layout.addSpacing(8)

        layout.addWidget(label(t("shortcut"), "muted"))
        row = QHBoxLayout()
        self.keys = QHBoxLayout()
        self.keys.addWidget(label(t("none"), "muted"))
        row.addLayout(self.keys)
        row.addStretch()
        self.recorder = Recorder(t)
        self.recorder.captured.connect(self.set_keys)
        row.addWidget(self.recorder)
        layout.addLayout(row)
        self.note = label(t("record_tip"), "note")
        self.note.setWordWrap(True)
        self.note.setMinimumHeight(40)
        layout.addWidget(self.note)

        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button(t("cancel"), self.reject))
        row.addWidget(button(t("save"), self.save, "primary"))
        layout.addLayout(row)

    def set_keys(self, mods, vk):
        self.mods, self.vk = mods, vk
        old = self.keys.takeAt(0).widget()
        old.hide()
        old.deleteLater()
        self.keys.addWidget(keycaps(mods, vk))
        self.note.setText(self.t("recorded" if winapi.uses_start_menu(mods, vk) else "running_only"))

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(self, self.t("chooseFile"))
        if path:
            self.fill(Path(path).stem, os.path.normpath(path))

    def pick_app(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            apps = winapi.installed_apps()
        except Exception as error:
            QMessageBox.warning(self, self.t("brand"), str(error))
            return
        finally:
            QApplication.restoreOverrideCursor()
        picker = AppPicker(self, self.t, apps)
        if picker.exec() and picker.list.currentItem():
            self.fill(*picker.choice())

    def fill(self, name, target):
        self.path.setText(target)
        self.name.setText(name)

    def save(self):
        t = self.t
        target = self.path.text().strip().strip('"')
        if not target or not self.vk:
            self.note.setText(t("chooseTarget" if not target else "chooseKey"))
            return
        if any((x["Mods"], x["Key"]) == (self.mods, self.vk) for x in self.window_.store.items):
            self.note.setText(t("duplicate"))
            return
        item = {"Name": self.name.text().strip() or Path(target).stem, "Path": target,
                "Mods": self.mods, "Key": self.vk}
        winapi.remove_link(self.mods, self.vk)  # رابط قديم متبقٍ إن وجد
        # تأكد أولاً أن التركيبة ليست محجوزة
        if not winapi.register_hotkey(0xBFFF, self.mods, self.vk):
            self.note.setText(t("busy"))
            return
        winapi.unregister_hotkey(0xBFFF)
        self.window_.store.items.append(item)
        self.window_.store.save()
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self, store, hotkeys):
        super().__init__()
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.store, self.hotkeys = store, hotkeys
        self.quitting = False
        self._resize_cursor_widget = None
        self.resize(940, 680)
        self.setMinimumSize(780, 560)
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.activated.connect(
            lambda reason: reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) and self.reveal())
        self.build()

    def t(self, key):
        return TEXTS[self.store.lang][key]

    def build(self):
        t = self.t
        app = QApplication.instance()
        app.setLayoutDirection(Qt.RightToLeft if self.store.lang == "ar" else Qt.LeftToRight)
        app.setStyleSheet(STYLE.format(**PALETTES[self.store.theme]))
        self.setWindowTitle(t("title"))

        root = QWidget(objectName="root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.titlebar = TitleBar(self, t)
        outer.addWidget(self.titlebar)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 8, 24, 18)
        layout.setSpacing(17)
        outer.addWidget(content, 1)

        hero = QFrame(objectName="hero")
        header = QHBoxLayout(hero)
        header.setContentsMargins(22, 18, 22, 18)
        header.setSpacing(15)
        logo = QLabel()
        logo.setPixmap(app_icon().pixmap(54, 54))
        logo.setFixedSize(54, 54)
        header.addWidget(logo, alignment=Qt.AlignVCenter)
        titles = QVBoxLayout()
        titles.setSpacing(4)
        titles.addWidget(label(t("brand"), "brand"))
        titles.addWidget(label(t("hint"), "muted"))
        header.addLayout(titles, 1)
        settings = QHBoxLayout()
        settings.setSpacing(9)
        for tip, options, current, slot in (
                (t("language"), LANGUAGES, self.store.lang, self.set_language),
                (t("appearance"), {k: t(k) for k in PALETTES}, self.store.theme, self.set_theme)):
            combo = QComboBox()
            combo.setToolTip(tip)
            combo.setAccessibleName(tip)
            combo.setMinimumWidth(118)
            for code, text in options.items():
                combo.addItem(text, code)
            combo.setCurrentIndex(combo.findData(current))
            combo.activated.connect(lambda _, c=combo, s=slot: s(c.currentData()))
            settings.addWidget(combo)
        header.addLayout(settings)
        layout.addWidget(hero)

        tools = QHBoxLayout()
        tools.setSpacing(10)
        self.search = QLineEdit(placeholderText=f"⌕   {t('search')}")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.refresh)
        tools.addWidget(self.search, 1)
        self.item_count = QLabel(str(len(self.store.items)), objectName="count")
        self.item_count.setAlignment(Qt.AlignCenter)
        self.item_count.setMinimumWidth(44)
        tools.addWidget(self.item_count)
        tools.addWidget(button(f"＋  {t('add')}", self.add, "primary"))
        layout.addLayout(tools)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.viewport().setAutoFillBackground(False)
        layout.addWidget(self.scroll, 1)
        status_bar = QFrame(objectName="statusBar")
        status_layout = QHBoxLayout(status_bar)
        status_layout.setContentsMargins(14, 10, 16, 10)
        status_layout.setSpacing(9)
        status_layout.addWidget(label("●", "statusDot"))
        status = label(t("status"), "note")
        status.setWordWrap(True)
        status_layout.addWidget(status, 1)
        layout.addWidget(status_bar)
        self.setCentralWidget(root)
        app.installEventFilter(self)

        menu = QMenu(self)
        menu.addAction(t("tray_show"), self.reveal)
        menu.addAction(t("tray_exit"), self.quit)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip(t("tray_tip"))
        self.refresh()

    def eventFilter(self, watched, event):
        if (hasattr(self, "titlebar") and watched in self.titlebar.drag_widgets
                and event.type() in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick)
                and event.button() == Qt.LeftButton):
            if event.type() == QEvent.MouseButtonDblClick:
                self.titlebar.toggle_maximize()
                return True
            handle = self.windowHandle()
            if handle is not None:
                handle.startSystemMove()
                return True

        if isinstance(watched, QWidget) and watched.window() is self:
            if event.type() == QEvent.MouseMove and not self.isMaximized():
                pos = self.mapFromGlobal(event.globalPosition().toPoint())
                edge = self._resize_edge(pos.x(), pos.y())
                if edge:
                    cursor = {
                        Qt.LeftEdge | Qt.TopEdge: Qt.SizeFDiagCursor,
                        Qt.RightEdge | Qt.BottomEdge: Qt.SizeFDiagCursor,
                        Qt.RightEdge | Qt.TopEdge: Qt.SizeBDiagCursor,
                        Qt.LeftEdge | Qt.BottomEdge: Qt.SizeBDiagCursor,
                        Qt.LeftEdge | Qt.RightEdge: Qt.SizeHorCursor,
                        Qt.TopEdge | Qt.BottomEdge: Qt.SizeVerCursor,
                        Qt.LeftEdge: Qt.SizeHorCursor,
                        Qt.RightEdge: Qt.SizeHorCursor,
                        Qt.TopEdge: Qt.SizeVerCursor,
                        Qt.BottomEdge: Qt.SizeVerCursor,
                    }.get(edge, Qt.SizeAllCursor)
                    watched.setCursor(cursor)
                    self._resize_cursor_widget = watched
                elif self._resize_cursor_widget is watched:
                    watched.unsetCursor()
                    self._resize_cursor_widget = None
            elif (event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton
                  and not self.isMaximized()):
                pos = self.mapFromGlobal(event.globalPosition().toPoint())
                edge = self._resize_edge(pos.x(), pos.y())
                if edge:
                    handle = self.windowHandle()
                    if handle is not None and handle.startSystemResize(edge):
                        return True
        return super().eventFilter(watched, event)

    def _resize_edge(self, x, y):
        margin = 8
        left, right = x <= margin, x >= self.width() - margin
        top, bottom = y <= margin, y >= self.height() - margin
        if left and top:
            return Qt.LeftEdge | Qt.TopEdge
        if right and top:
            return Qt.RightEdge | Qt.TopEdge
        if left and bottom:
            return Qt.LeftEdge | Qt.BottomEdge
        if right and bottom:
            return Qt.RightEdge | Qt.BottomEdge
        if left:
            return Qt.LeftEdge
        if right:
            return Qt.RightEdge
        if top:
            return Qt.TopEdge
        if bottom:
            return Qt.BottomEdge
        return 0

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange and hasattr(self, "titlebar"):
            self.titlebar.update_state()

    def refresh(self):
        t = self.t
        self.item_count.setText(str(len(self.store.items)))
        cards = QWidget(objectName="cards")
        layout = QVBoxLayout(cards)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(10)
        query = self.search.text().casefold()
        shown = [x for x in self.store.items if query in f'{x["Name"]} {x["Path"]}'.casefold()]
        for item in shown:
            layout.addWidget(Card(item, t, self.launch, self.remove))
        if not shown:
            layout.addStretch()
            if self.store.items:
                layout.addWidget(label(t("no_results"), "muted"), alignment=Qt.AlignCenter)
            else:
                empty = QFrame(objectName="emptyState")
                empty.setMinimumHeight(260)
                empty_layout = QVBoxLayout(empty)
                empty_layout.setContentsMargins(28, 26, 28, 26)
                empty_layout.setSpacing(11)
                empty_layout.addStretch(1)
                empty_logo = QLabel()
                empty_logo.setPixmap(app_icon().pixmap(68, 68))
                empty_layout.addWidget(empty_logo, alignment=Qt.AlignCenter)
                empty_layout.addWidget(keycaps(winapi.MOD_CTRL | winapi.MOD_ALT, ord("K")), alignment=Qt.AlignCenter)
                empty_layout.addWidget(label(t("empty_title"), "heading"), alignment=Qt.AlignCenter)
                empty_layout.addWidget(label(t("empty_body"), "muted"), alignment=Qt.AlignCenter)
                empty_layout.addStretch(1)
                layout.addWidget(empty, 1)
        layout.addStretch()
        self.scroll.setWidget(cards)

    def set_language(self, code):
        self.store.lang = code
        self.store.set("language", code)
        QTimer.singleShot(0, self.build)

    def set_theme(self, theme):
        self.store.theme = theme
        self.store.set("theme", theme)
        QTimer.singleShot(0, self.build)

    def add(self):
        self.hotkeys.clear()  # حتى تصل ضغطات المفاتيح إلى المسجّل
        AddDialog(self).exec()
        self.hotkeys.activate(self.store.items)
        self.refresh()

    def remove(self, item):
        winapi.remove_link(item["Mods"], item["Key"])
        self.store.items.remove(item)
        self.store.save()
        self.hotkeys.activate(self.store.items)
        QTimer.singleShot(0, self.refresh)

    def launch(self, target):
        try:
            winapi.launch(target)
        except Exception as error:
            QMessageBox.warning(self, self.t("brand"), f'{self.t("launchError")}:\n{target}\n{error}')

    def reveal(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit(self):
        self.quitting = True
        self.hotkeys.clear()
        self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        if self.quitting or not QSystemTrayIcon.isSystemTrayAvailable():
            self.hotkeys.clear()
            event.accept()
            QApplication.quit()
            return
        event.ignore()
        self.hide()
        self.tray.showMessage(self.t("brand"), self.t("tray_hidden"), app_icon(), 2500)


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(app_icon())

    # نسخة واحدة فقط: التشغيل الثاني يُظهر النافذة الأولى
    name = "Mafateeh-" + os.environ.get("USERNAME", "user")
    socket = QLocalSocket()
    socket.connectToServer(name)
    if socket.waitForConnected(300):
        return 0
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.listen(name)

    store = Store()
    window = MainWindow(store, None)
    window.hotkeys = Hotkeys(window.launch)
    app.installNativeEventFilter(window.hotkeys)
    window.hotkeys.activate(store.items)
    server.newConnection.connect(window.reveal)
    window.tray.show()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
