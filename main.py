import sys
from PySide6.QtWidgets import QApplication
from n64studio.window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("N64 Studio")
    app.setOrganizationName("N64 Studio")
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
