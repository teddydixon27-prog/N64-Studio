import shlex
import subprocess
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFileDialog, QMessageBox, QLineEdit,
    QDialog, QFormLayout, QCheckBox, QDialogButtonBox, QFrame, QSplitter
)

from .storage import load_data, save_data
from .input_bindings import InputBindingsDialog, write_mupen_input_config

ROM_FILTER = "Nintendo 64 ROMs (*.z64 *.n64 *.v64);;All files (*.*)"


class SettingsDialog(QDialog):
    def __init__(self, data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("N64 Studio Settings")
        self.setMinimumWidth(560)
        self.data = data
        layout = QVBoxLayout(self)
        form = QFormLayout()

        emulator_row = QHBoxLayout()
        self.emulator = QLineEdit(data.get("emulator", ""))
        browse = QPushButton("Browse...")
        browse.clicked.connect(self.pick_emulator)
        emulator_row.addWidget(self.emulator, 1)
        emulator_row.addWidget(browse)
        form.addRow("Mupen64Plus executable:", emulator_row)

        self.fullscreen = QCheckBox("Launch games in fullscreen")
        self.fullscreen.setChecked(bool(data.get("fullscreen", False)))
        form.addRow("Display:", self.fullscreen)

        self.extra = QLineEdit(data.get("extra_args", ""))
        self.extra.setPlaceholderText("Optional extra command-line arguments")
        form.addRow("Extra arguments:", self.extra)
        layout.addLayout(form)

        hint = QLabel(
            "Choose the Mupen64Plus Windows executable from your emulator package. "
            "Do not choose a plugin DLL."
        )
        hint.setWordWrap(True)
        hint.setObjectName("muted")
        layout.addWidget(hint)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def pick_emulator(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Mupen64Plus executable", "",
            "Applications (*.exe);;All files (*.*)"
        )
        if path:
            self.emulator.setText(path)

    def values(self):
        return {
            "emulator": self.emulator.text().strip(),
            "fullscreen": self.fullscreen.isChecked(),
            "extra_args": self.extra.text().strip(),
        }


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.data = load_data()
        self.setWindowTitle("N64 Studio")
        self.resize(1080, 700)
        self.setMinimumSize(820, 540)
        self.build_ui()
        self.refresh()

    def build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        header = QHBoxLayout()
        brand = QVBoxLayout()
        title = QLabel("N64 STUDIO")
        title.setObjectName("title")
        subtitle = QLabel("Your Nintendo 64 game library")
        subtitle.setObjectName("muted")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        header.addStretch()

        add_button = QPushButton("+  Add Games")
        add_button.setObjectName("primary")
        add_button.clicked.connect(self.add_games)
        header.addWidget(add_button)

        input_button = QPushButton("Input Bindings")
        input_button.clicked.connect(self.open_input_bindings)
        header.addWidget(input_button)

        settings_button = QPushButton("Settings")
        settings_button.clicked.connect(self.open_settings)
        header.addWidget(settings_button)
        root.addLayout(header)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setObjectName("line")
        root.addWidget(divider)

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search your library...")
        self.search.textChanged.connect(self.refresh)
        toolbar.addWidget(self.search, 1)

        remove_button = QPushButton("Remove selected")
        remove_button.clicked.connect(self.remove_selected)
        toolbar.addWidget(remove_button)
        self.remove_button = remove_button
        root.addLayout(toolbar)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.games = QListWidget()
        self.games.setSpacing(5)
        self.games.itemDoubleClicked.connect(self.launch_selected)
        self.games.currentItemChanged.connect(self.show_details)
        splitter.addWidget(self.games)

        details = QWidget()
        detail_layout = QVBoxLayout(details)
        detail_layout.setContentsMargins(22, 18, 22, 18)
        self.game_title = QLabel("Select a game")
        self.game_title.setObjectName("gameTitle")
        self.game_title.setWordWrap(True)
        self.game_path = QLabel("Add a ROM to your library to get started.")
        self.game_path.setObjectName("muted")
        self.game_path.setWordWrap(True)
        detail_layout.addWidget(self.game_title)
        detail_layout.addWidget(self.game_path)
        detail_layout.addStretch()

        self.play_button = QPushButton("Play Game")
        self.play_button.setObjectName("primary")
        self.play_button.clicked.connect(self.launch_selected)
        detail_layout.addWidget(self.play_button)
        splitter.addWidget(details)
        splitter.setSizes([560, 440])
        root.addWidget(splitter, 1)

        footer = QLabel("N64 Studio front-end | Powered by your configured Mupen64Plus installation")
        footer.setObjectName("muted")
        root.addWidget(footer)

        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self.open_settings)
        self.menuBar().addAction(settings_action)
        input_action = QAction("Input Bindings", self)
        input_action.triggered.connect(self.open_input_bindings)
        self.menuBar().addAction(input_action)

        self.setStyleSheet("""
            QMainWindow, QWidget { background: #151923; color: #eef2ff; font-size: 14px; }
            QLabel#title { font-size: 29px; font-weight: 800; letter-spacing: 2px; color: #ffffff; }
            QLabel#gameTitle { font-size: 24px; font-weight: 700; }
            QLabel#muted { color: #9ba6bd; }
            QLineEdit, QListWidget {
                background: #202737; border: 1px solid #303b50; border-radius: 9px;
                padding: 10px; selection-background-color: #435fd6;
            }
            QListWidget::item { padding: 12px; border-radius: 7px; }
            QListWidget::item:selected { background: #344b9b; }
            QPushButton {
                background: #293348; border: 1px solid #3b4962; border-radius: 9px;
                padding: 10px 15px; font-weight: 600;
            }
            QPushButton:hover { background: #35435d; }
            QPushButton#primary { background: #536ff0; border: 0; color: white; padding: 13px 18px; }
            QPushButton#primary:hover { background: #6982ff; }
            QFrame#line { color: #303b50; }
            QMenuBar { background: #151923; }
            QMenuBar::item { padding: 7px 12px; }
            QMenu { background: #202737; border: 1px solid #3b4962; }
            QMenu::item:selected { background: #435fd6; }
        """)

    def selected_path(self):
        item = self.games.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def refresh(self):
        selected = self.selected_path() if hasattr(self, "games") else None
        query = self.search.text().strip().lower() if hasattr(self, "search") else ""
        self.games.clear()
        for rom in self.data.get("roms", []):
            path = Path(rom)
            title = path.stem
            if query and query not in title.lower() and query not in str(path).lower():
                continue
            item = QListWidgetItem("🎮  " + title)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(str(path))
            self.games.addItem(item)
            if str(path) == selected:
                self.games.setCurrentItem(item)
        if self.games.count() and self.games.currentRow() < 0:
            self.games.setCurrentRow(0)
        if not self.games.count():
            self.game_title.setText("Your library is empty")
            self.game_path.setText("Click Add Games and choose your N64 ROM files.")
        self.show_details(self.games.currentItem(), None)

    def show_details(self, current, previous):
        if current:
            path = current.data(Qt.ItemDataRole.UserRole)
            self.game_title.setText(Path(path).stem)
            self.game_path.setText(path)
        self.play_button.setEnabled(bool(current))
        self.remove_button.setEnabled(bool(current))

    def add_games(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Add Nintendo 64 ROMs", "", ROM_FILTER
        )
        if not paths:
            return
        known = {str(Path(p).resolve()).lower() for p in self.data.get("roms", [])}
        for path in paths:
            resolved = str(Path(path).resolve())
            if resolved.lower() not in known:
                self.data.setdefault("roms", []).append(resolved)
                known.add(resolved.lower())
        save_data(self.data)
        self.refresh()

    def remove_selected(self):
        path = self.selected_path()
        if not path:
            return
        self.data["roms"] = [
            item for item in self.data.get("roms", [])
            if str(Path(item)) != path
        ]
        save_data(self.data)
        self.refresh()

    def open_settings(self):
        dialog = SettingsDialog(self.data, self)
        if dialog.exec():
            self.data.update(dialog.values())
            save_data(self.data)

    def open_input_bindings(self):
        dialog = InputBindingsDialog(self.data.get("input_bindings", {}), self)
        if dialog.exec():
            self.data["input_bindings"] = dialog.values()
            save_data(self.data)
            try:
                write_mupen_input_config(self.data["input_bindings"])
                QMessageBox.information(
                    self, "Input bindings saved",
                    "Your controller bindings have been saved for Mupen64Plus. "
                    "Close and relaunch any running game to use them."
                )
            except OSError as exc:
                QMessageBox.critical(self, "Could not save bindings", str(exc))

    def launch_selected(self, *_):
        rom = self.selected_path()
        if not rom:
            return
        if not Path(rom).is_file():
            QMessageBox.warning(self, "ROM not found", "This ROM file no longer exists:\n" + rom)
            return

        emulator = self.data.get("emulator", "")
        if not emulator or not Path(emulator).is_file():
            QMessageBox.information(
                self, "Set up the emulator",
                "Open Settings and select the Mupen64Plus Windows executable first."
            )
            self.open_settings()
            emulator = self.data.get("emulator", "")
        if not emulator or not Path(emulator).is_file():
            return

        try:
            if self.data.get("input_bindings"):
                write_mupen_input_config(self.data["input_bindings"])
        except OSError as exc:
            QMessageBox.critical(self, "Input configuration error", str(exc))
            return

        args = [emulator]
        if self.data.get("fullscreen"):
            args.append("--fullscreen")
        extra = self.data.get("extra_args", "")
        if extra:
            try:
                args.extend(shlex.split(extra, posix=False))
            except ValueError as exc:
                QMessageBox.warning(self, "Invalid arguments", str(exc))
                return
        args.append(rom)

        try:
            subprocess.Popen(args, cwd=str(Path(emulator).parent))
        except OSError as exc:
            QMessageBox.critical(self, "Could not launch emulator", str(exc))
