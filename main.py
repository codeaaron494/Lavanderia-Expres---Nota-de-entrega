
import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor

from app.ui.main_window import MainWindow


def main():

    app = QApplication(sys.argv)

    # Tema claro
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(
        QPalette.ColorRole.Window, QColor("#F5F8FC")
    )
    palette.setColor(
        QPalette.ColorRole.WindowText, QColor("#263445")
    )
    palette.setColor(
        QPalette.ColorRole.Base, QColor("#FFFFFF")
    )
    palette.setColor(
        QPalette.ColorRole.Text, QColor("#263445")
    )
    palette.setColor(
        QPalette.ColorRole.Button, QColor("#FFFFFF")
    )
    palette.setColor(
        QPalette.ColorRole.ButtonText, QColor("#263445")
    )
    palette.setColor(
        QPalette.ColorRole.Highlight, QColor("#2878C8")
    )
    palette.setColor(
        QPalette.ColorRole.HighlightedText, QColor("#FFFFFF")
    )

    app.setPalette(palette)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
