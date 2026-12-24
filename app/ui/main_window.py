
from pathlib import Path

from app.ui.import_view import ImportView

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QStackedWidget,
)


# Ruta de los recursos del proyecto
PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOGO_PATH = PROJECT_ROOT / "app" / "resources" / "logo_lavanderia.webp"


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Lavandería Exprés | Gestor de documentos")
        self.setMinimumSize(1050, 680)
        self.resize(1200, 760)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #F5F8FC;
            }

            QLabel {
                color: #263445;
            }

            QPushButton {
                border: none;
                text-align: left;
                padding: 12px 16px;
                border-radius: 8px;
                color: #425466;
                font-size: 14px;
            }

            QPushButton:hover {
                background-color: #E8F2FC;
                color: #2878C8;
            }

            QPushButton[active="true"] {
                background-color: #DCEEFF;
                color: #1769AA;
                font-weight: bold;
            }
        """)

        self.create_interface()

    def create_interface(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Crear barra lateral
        self.sidebar = self.create_sidebar()
        main_layout.addWidget(self.sidebar)

        # Área principal
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(32, 28, 32, 28)
        content_layout.setSpacing(20)

        self.page_title = QLabel("Inicio")
        self.page_title.setStyleSheet("""
            font-size: 25px;
            font-weight: bold;
            color: #263445;
        """)

        # Contenedor de páginas
        self.pages = QStackedWidget()

        # Página de inicio
        self.pages.addWidget(self.create_dashboard())

        # Instancia de ImportView conservada para acceder
        # a las boletas seleccionadas y procesadas.
        self.import_view = ImportView()
        self.pages.addWidget(self.import_view)

        # Páginas pendientes de desarrollo
        self.pages.addWidget(
            self.create_placeholder("Documentos procesados")
        )

        self.pages.addWidget(
            self.create_placeholder("Configuración")
        )

        content_layout.addWidget(self.page_title)
        content_layout.addWidget(self.pages)

        main_layout.addWidget(content, 1)

    def create_sidebar(self):

        sidebar = QFrame()
        sidebar.setFixedWidth(235)
        sidebar.setStyleSheet("""
            QFrame {
                background-color: #FFFFFF;
                border-right: 1px solid #E5EAF0;
            }
        """)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 25, 18, 20)
        layout.setSpacing(12)

        # Logo
        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if LOGO_PATH.exists():
            pixmap = QPixmap(str(LOGO_PATH))
            logo.setPixmap(
                pixmap.scaled(
                    135,
                    135,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )
        else:
            logo.setText("LOGO NO ENCONTRADO")

        layout.addWidget(logo)

        brand = QLabel("Lavandería Exprés")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
            color: #1769AA;
        """)

        layout.addWidget(brand)

        subtitle = QLabel("GESTOR DE DOCUMENTOS")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("""
            font-size: 9px;
            color: #8996A5;
            letter-spacing: 1px;
        """)

        layout.addWidget(subtitle)
        layout.addSpacing(25)

        # Navegación
        self.navigation_buttons = []

        menu_items = [
            ("Inicio", 0),
            ("Importar boletas", 1),
            ("Documentos procesados", 2),
            ("Configuración", 3),
        ]

        for name, index in menu_items:
            button = QPushButton(name)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setProperty("active", index == 0)

            button.clicked.connect(
                lambda checked=False, i=index, n=name:
                self.change_page(i, n)
            )

            self.navigation_buttons.append(button)
            layout.addWidget(button)

        layout.addStretch()

        footer = QLabel("Lavandería Exprés\nSistema de gestión")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet("""
            font-size: 10px;
            color: #9AA6B2;
        """)

        layout.addWidget(footer)

        return sidebar

    def create_dashboard(self):

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(20)

        welcome = QLabel("Bienvenido a Lavandería Exprés")
        welcome.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
            color: #263445;
        """)

        description = QLabel(
            "Administra tus boletas y genera documentos "
            "personalizados para tus clientes."
        )
        description.setStyleSheet("""
            font-size: 14px;
            color: #718096;
        """)

        layout.addWidget(welcome)
        layout.addWidget(description)
        layout.addSpacing(15)

        # Tarjetas de acciones
        actions = [
            ("Importar boletas", "Selecciona tus archivos PDF.", 1),
            ("Documentos procesados", "Consulta tus documentos generados.", 2),
            ("Configuración", "Personaliza los datos de la lavandería.", 3),
        ]

        for title, description, index in actions:

            card = QFrame()
            card.setObjectName("actionCard")

            card.setStyleSheet("""
                QFrame#actionCard {
                    background-color: #FFFFFF;
                    border: 1px solid #E5EAF0;
                    border-radius: 12px;
                }

                QFrame#actionCard QLabel {
                    background-color: transparent;
                    border: none;
                }
            """)

            card.setMinimumHeight(155)

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(22, 18, 22, 18)

            title_label = QLabel(title)
            title_label.setStyleSheet("""
                font-size: 17px;
                font-weight: bold;
                color: #2878C8;
                border: none;
                background: transparent;
            """)

            description_label = QLabel(description)
            description_label.setStyleSheet("""
                font-size: 13px;
                color: #718096;
                border: none;
                background: transparent;
            """)

            action_button = QPushButton("Abrir sección →")
            action_button.setStyleSheet("""
                QPushButton {
                    background-color: #2878C8;
                    color: white;
                    text-align: center;
                    max-width: 160px;
                }

                QPushButton:hover {
                    background-color: #1769AA;
                    color: white;
                }
            """)

            action_button.clicked.connect(
                lambda checked=False, i=index:
                self.change_page(i, actions[i - 1][0])
            )

            card_layout.addWidget(title_label)
            card_layout.addWidget(description_label)
            card_layout.addSpacing(8)
            card_layout.addWidget(action_button)

            layout.addWidget(card)

        layout.addStretch()

        return page

    def create_placeholder(self, title):

        page = QWidget()
        layout = QVBoxLayout(page)

        message = QLabel(
            f"{title}\n\nEsta sección se desarrollará próximamente."
        )
        message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        message.setStyleSheet("""
            font-size: 17px;
            color: #718096;
        """)

        layout.addWidget(message)

        return page

    def change_page(self, index, title):

        self.pages.setCurrentIndex(index)
        self.page_title.setText(title)

        for i, button in enumerate(self.navigation_buttons):
            button.setProperty("active", i == index)

            button.style().unpolish(button)
            button.style().polish(button)
            button.update()
