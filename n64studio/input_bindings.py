import configparser
import os
from pathlib import Path

import pygame
from PySide6.QtCore import Qt, QTimer, QEvent
from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QGridLayout, QMessageBox, QDialogButtonBox
)

CONTROLS = [
    ("A Button", "A Button"), ("B Button", "B Button"),
    ("Start", "Start"), ("Z Trigger", "Z Trig"),
    ("L Trigger", "L Trig"), ("R Trigger", "R Trig"),
    ("D-pad Up", "DPad U"), ("D-pad Down", "DPad D"),
    ("D-pad Left", "DPad L"), ("D-pad Right", "DPad R"),
    ("C Up", "C Button U"), ("C Down", "C Button D"),
    ("C Left", "C Button L"), ("C Right", "C Button R"),
    ("Analogue X", "X Axis"), ("Analogue Y", "Y Axis"),
]
DEFAULT_KEYBOARD = {
    "A Button": "key(120)", "B Button": "key(122)", "Start": "key(13)",
    "Z Trig": "key(99)", "L Trig": "key(97)", "R Trig": "key(115)",
    "DPad U": "key(273)", "DPad D": "key(274)",
    "DPad L": "key(276)", "DPad R": "key(275)",
    "C Button U": "key(105)", "C Button D": "key(107)",
    "C Button L": "key(106)", "C Button R": "key(108)",
    "X Axis": "key(276,275)", "Y Axis": "key(273,274)",
}


class InputBindingsDialog(QDialog):
    def __init__(self, saved, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setWindowTitle("N64 Studio - Input Bindings")
        self.setMinimumWidth(650)
        self.saved = dict(saved or {})
        self.bindings = dict(self.saved.get("bindings", DEFAULT_KEYBOARD))
        self.mode = QComboBox()
        self.mode.addItems(["Keyboard", "Controller"])
        self.mode.setCurrentText(self.saved.get("mode", "Keyboard"))
        self.devices = QComboBox()
        self.status = QLabel("Choose Keyboard or Controller, then bind each N64 control.")
        self.status.setWordWrap(True)
        self.capture_key = None
        self.capture_label = None
        self.capture_armed = False
        self.initial_buttons = []
        self.initial_hats = []
        self.initial_axes = []
        self.joystick = None
        self._pygame_ready = False

        root = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Input device:"))
        top.addWidget(self.mode)
        top.addWidget(QLabel("Controller:"))
        top.addWidget(self.devices, 1)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh_devices)
        top.addWidget(refresh)
        root.addLayout(top)

        grid = QGridLayout()
        grid.addWidget(QLabel("N64 control"), 0, 0)
        grid.addWidget(QLabel("Current binding"), 0, 1)
        grid.addWidget(QLabel("Change"), 0, 2)
        self.value_labels = {}
        for row, (label, key) in enumerate(CONTROLS, 1):
            grid.addWidget(QLabel(label), row, 0)
            value = QLabel(self.bindings.get(key, "Not bound"))
            value.setMinimumWidth(190)
            self.value_labels[key] = value
            grid.addWidget(value, row, 1)
            button = QPushButton("Bind...")
            button.clicked.connect(lambda checked=False, k=key, l=label: self.begin_capture(k, l))
            grid.addWidget(button, row, 2)
        root.addLayout(grid)
        root.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self.mode.currentTextChanged.connect(self.update_mode)
        self.refresh_devices()
        self.update_mode()
        self.timer = QTimer(self)
        self.timer.setInterval(15)
        self.timer.timeout.connect(self.poll_input)
        app = QApplication.instance()
        if app:
            app.installEventFilter(self)

    def refresh_devices(self):
        self.devices.clear()
        try:
            pygame.init()
            pygame.joystick.init()
            self._pygame_ready = True
            for i in range(pygame.joystick.get_count()):
                joy = pygame.joystick.Joystick(i)
                self.devices.addItem(joy.get_name(), i)
        except Exception as exc:
            self.status.setText("Controller detection unavailable: " + str(exc))
        if self.devices.count() == 0:
            self.devices.addItem("No controller detected", -1)

    def update_mode(self, *_):
        controller = self.mode.currentText() == "Controller"
        self.devices.setEnabled(controller)
        if controller and self.devices.currentData() == -1:
            self.status.setText("Connect your Xbox controller in Windows Bluetooth settings, then press Refresh.")
        elif not self.capture_key:
            self.status.setText("Click Bind... and press a key or controller input.")

    def begin_capture(self, key, label):
        if self.mode.currentText() == "Controller":
            if self.devices.currentData() is None or self.devices.currentData() < 0:
                self.status.setText("No controller found. Connect it and press Refresh.")
                return
            try:
                if self.joystick:
                    self.joystick.quit()
                self.joystick = pygame.joystick.Joystick(self.devices.currentData())
                self.joystick.init()
            except Exception as exc:
                self.status.setText("Could not open controller: " + str(exc))
                return
        self.capture_key = key
        self.capture_label = label
        self.capture_armed = True
        self.status.setText("Waiting for a key or controller input for " + label + " (Esc cancels)...")
        if self.joystick:
            pygame.event.pump()
            self.initial_buttons = [self.joystick.get_button(i) for i in range(self.joystick.get_numbuttons())]
            self.initial_hats = [self.joystick.get_hat(i) for i in range(self.joystick.get_numhats())]
            self.initial_axes = [self.joystick.get_axis(i) for i in range(self.joystick.get_numaxes())]
        self.timer.start()

    def poll_input(self):
        if not self.capture_key:
            self.timer.stop()
            return
        try:
            if self.mode.currentText() == "Controller" and self.joystick:
                pygame.event.pump()
                buttons = [self.joystick.get_button(i) for i in range(self.joystick.get_numbuttons())]
                hats = [self.joystick.get_hat(i) for i in range(self.joystick.get_numhats())]
                axes = [self.joystick.get_axis(i) for i in range(self.joystick.get_numaxes())]
                for button in range(self.joystick.get_numbuttons()):
                    if self.joystick.get_button(button) and (button >= len(self.initial_buttons) or not self.initial_buttons[button]):
                        self.set_binding(self.capture_key, f"button({button})")
                        return
                for hat in range(self.joystick.get_numhats()):
                    x, y = self.joystick.get_hat(hat)
                    old_x, old_y = self.initial_hats[hat] if hat < len(self.initial_hats) else (0, 0)
                    if (x or y) and (x, y) != (old_x, old_y):
                        direction = "right" if x > 0 else "left" if x < 0 else "up" if y > 0 else "down"
                        self.set_binding(self.capture_key, f"hat({hat} {direction})")
                        return
                for axis in range(self.joystick.get_numaxes()):
                    value = self.joystick.get_axis(axis)
                    old_value = self.initial_axes[axis] if axis < len(self.initial_axes) else 0.0
                    if abs(value - old_value) > 0.55 and abs(value) > 0.5:
                        sign = "+" if value > 0 else "-"
                        self.set_binding(self.capture_key, f"axis({axis}{sign})")
                        return
        except Exception as exc:
            self.status.setText("Input read error: " + str(exc))
            self.timer.stop()
            self.capture_key = None

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.KeyPress and self.capture_key and self.mode.currentText() == "Keyboard":
            if event.key() == Qt.Key.Key_Escape:
                self.capture_key = None
                self.timer.stop()
                self.status.setText("Binding cancelled.")
                return True
            key_map = {
                Qt.Key.Key_Up: pygame.K_UP, Qt.Key.Key_Down: pygame.K_DOWN,
                Qt.Key.Key_Left: pygame.K_LEFT, Qt.Key.Key_Right: pygame.K_RIGHT,
                Qt.Key.Key_Return: pygame.K_RETURN, Qt.Key.Key_Space: pygame.K_SPACE,
                Qt.Key.Key_Shift: pygame.K_LSHIFT, Qt.Key.Key_Control: pygame.K_LCTRL,
                Qt.Key.Key_Alt: pygame.K_LALT, Qt.Key.Key_Tab: pygame.K_TAB,
            }
            code = key_map.get(event.key())
            if code is None and event.text():
                try:
                    code = pygame.key.key_code(event.text().lower())
                except ValueError:
                    code = None
            if code is not None:
                self.set_binding(self.capture_key, f"key({code})")
                return True
        return super().eventFilter(watched, event)

    def set_binding(self, key, value):
        if key in ("X Axis", "Y Axis") and value.startswith("axis("):
            axis = value[5:-1]
            index = axis[:-1]
            value = f"axis({index}-,{index}+)"
        self.bindings[key] = value
        self.value_labels[key].setText(value)
        self.status.setText("Bound " + self.capture_label + " to " + value)
        self.capture_key = None
        self.capture_armed = False
        self.timer.stop()

    def values(self):
        device = self.devices.currentData() if self.mode.currentText() == "Controller" else -1
        name = self.devices.currentText() if self.mode.currentText() == "Controller" and device >= 0 else "Keyboard"
        return {"mode": self.mode.currentText(), "device": device, "name": name, "bindings": self.bindings}

    def closeEvent(self, event):
        if self.joystick:
            self.joystick.quit()
        super().closeEvent(event)


def write_mupen_input_config(settings):
    appdata = Path(os.environ.get("APPDATA", str(Path.home())))
    config_dir = appdata / "Mupen64Plus"
    config_dir.mkdir(parents=True, exist_ok=True)
    config_path = config_dir / "mupen64plus.cfg"
    config = configparser.ConfigParser(interpolation=None)
    config.optionxform = str
    if config_path.exists():
        config.read(config_path, encoding="utf-8")
    section = "Input-SDL-Control1"
    if not config.has_section(section):
        config.add_section(section)
    device_mode = settings.get("mode", "Keyboard")
    config.set(section, "version", "2")
    config.set(section, "mode", "1" if device_mode == "Controller" else "0")
    config.set(section, "device", str(settings.get("device", -1)))
    config.set(section, "name", settings.get("name", "Keyboard"))
    config.set(section, "plugged", "True")
    config.set(section, "plugin", "2")
    config.set(section, "mouse", "False")
    config.set(section, "AnalogDeadzone", '"4096,4096"')
    config.set(section, "AnalogPeak", '"32768,32768"')
    bindings = settings.get("bindings", {})
    for _, key in CONTROLS:
        value = bindings.get(key, "")
        config.set(section, key, f'"{value}"' if value else '""')
    with config_path.open("w", encoding="utf-8") as handle:
        config.write(handle, space_around_delimiters=True)
