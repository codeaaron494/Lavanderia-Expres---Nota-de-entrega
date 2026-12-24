
from decimal import Decimal
from pathlib import Path

from app.config.paths import DEFAULT_EXPORT_DIR, DEFAULT_IMPORT_DIR
from app.models.receipt import Receipt
from app.services.pdf_generator import resolve_logo_path
from app.services.storage import (
    AppSettings,
    DEFAULT_DUPLICATE_POLICY,
    DEFAULT_FILENAME_TEMPLATE,
    ReceiptStore,
    build_output_filename,
    load_settings,
    save_settings,
    validate_filename_template,
)
from app.ui.import_view import ImportView

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QLineEdit,
    QFileDialog,
    QMessageBox,
    QComboBox,
)


# Ruta de los recursos del proyecto (compatible con PyInstaller / sys._MEIPASS)
LOGO_PATH = resolve_logo_path()


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Lavandería Exprés | Gestor de documentos")
        self.setMinimumSize(1050, 680)
        self.resize(1200, 760)

        self.settings_path = DEFAULT_EXPORT_DIR.parent / "settings.json"
        self.receipts_path = DEFAULT_EXPORT_DIR.parent / "processed_receipts.json"

        self.settings, self.settings_warning = load_settings(self.settings_path)
        self.export_dir = self.settings.export_dir
        self.receipt_store = ReceiptStore(self.receipts_path)
        self.processed_entries = []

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
        self.import_view = ImportView(
            settings=self.settings,
            receipt_store=self.receipt_store,
        )
        self.import_view.records_changed.connect(
            self.refresh_processed_documents
        )
        self.pages.addWidget(self.import_view)

        # Vista de documentos procesados
        self.pages.addWidget(
            self.create_processed_documents_page()
        )

        # Vista de configuración
        self.pages.addWidget(
            self.create_settings_page()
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

    def create_processed_documents_page(self):

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(14)

        title = QLabel("Documentos procesados")
        title.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
            color: #263445;
        """)

        self.processed_folder_label = QLabel(
            f"Carpeta de salida: {self.export_dir}"
        )
        self.processed_folder_label.setWordWrap(True)
        self.processed_folder_label.setStyleSheet("""
            font-size: 13px;
            color: #718096;
        """)

        self.processed_warning_label = QLabel("")
        self.processed_warning_label.setWordWrap(True)
        self.processed_warning_label.setStyleSheet("""
            font-size: 12px;
            color: #B45309;
            background-color: #FEF3C7;
            border: 1px solid #FDE68A;
            border-radius: 6px;
            padding: 8px 10px;
        """)
        self.processed_warning_label.setVisible(False)

        layout.addWidget(title)
        layout.addWidget(self.processed_folder_label)
        layout.addWidget(self.processed_warning_label)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)

        refresh_button = QPushButton("Actualizar lista")
        refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_button.setStyleSheet("""
            QPushButton {
                background-color: #2878C8;
                color: white;
                padding: 10px 16px;
                border-radius: 8px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #1769AA;
            }
        """)
        refresh_button.clicked.connect(self.refresh_processed_documents)

        open_folder_button = QPushButton("Abrir carpeta")
        open_folder_button.setCursor(Qt.CursorShape.PointingHandCursor)
        open_folder_button.setStyleSheet("""
            QPushButton {
                background-color: #EDF1F5;
                color: #425466;
                padding: 10px 14px;
                border-radius: 8px;
            }

            QPushButton:hover {
                background-color: #DCE3EA;
            }
        """)
        open_folder_button.clicked.connect(self.open_export_folder)

        open_source_button = QPushButton("Abrir boleta original")
        open_source_button.setCursor(Qt.CursorShape.PointingHandCursor)
        open_source_button.setStyleSheet("""
            QPushButton {
                background-color: #EDF1F5;
                color: #425466;
                padding: 10px 14px;
                border-radius: 8px;
            }

            QPushButton:hover {
                background-color: #DCE3EA;
            }
        """)
        open_source_button.clicked.connect(self.open_selected_source_pdf)

        open_doc_button = QPushButton("Abrir nota")
        open_doc_button.setCursor(Qt.CursorShape.PointingHandCursor)
        open_doc_button.setStyleSheet("""
            QPushButton {
                background-color: #16845B;
                color: white;
                padding: 10px 16px;
                border-radius: 8px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #116B49;
            }
        """)
        open_doc_button.clicked.connect(self.open_selected_document)

        self.processed_search_input = QLineEdit()
        self.processed_search_input.setPlaceholderText(
            "Buscar por boleta, cliente, nota o archivo..."
        )
        self.processed_search_input.setClearButtonEnabled(True)
        self.processed_search_input.setStyleSheet("""
            QLineEdit {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                padding: 9px 12px;
                color: #263445;
                font-size: 13px;
            }

            QLineEdit:focus {
                border: 1px solid #2878C8;
            }
        """)
        self.processed_search_input.textChanged.connect(
            self._render_processed_table
        )

        buttons_layout.addWidget(refresh_button)
        buttons_layout.addWidget(open_folder_button)
        buttons_layout.addStretch()
        buttons_layout.addWidget(open_source_button)
        buttons_layout.addWidget(open_doc_button)

        layout.addLayout(buttons_layout)
        layout.addWidget(self.processed_search_input)

        self.processed_table = QTableWidget()
        self.processed_table.verticalHeader().setVisible(False)
        self.processed_table.setColumnCount(8)
        self.processed_table.setHorizontalHeaderLabels([
            "N.º",
            "Boleta",
            "Cliente",
            "Fecha",
            "Total",
            "Estado",
            "Nota generada",
            "Archivo"
        ])
        self.processed_table.horizontalHeader().setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.Stretch
        )
        self.processed_table.horizontalHeader().setSectionResizeMode(
            7,
            QHeaderView.ResizeMode.Stretch
        )
        self.processed_table.setColumnWidth(0, 48)
        self.processed_table.setColumnWidth(1, 105)
        self.processed_table.setColumnWidth(3, 95)
        self.processed_table.setColumnWidth(4, 90)
        self.processed_table.setColumnWidth(5, 110)
        self.processed_table.setColumnWidth(6, 115)
        self.processed_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.processed_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        self.processed_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.processed_table.cellDoubleClicked.connect(
            lambda row, _col: self.open_selected_document(row)
        )
        self.processed_table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #E5EAF0;
                border-radius: 8px;
                gridline-color: #EDF1F5;
                padding: 5px;
            }

            QHeaderView::section {
                background-color: #F5F8FC;
                color: #425466;
                padding: 10px;
                border: none;
                font-weight: bold;
            }
        """)

        layout.addWidget(self.processed_table)

        self.processed_counter = QLabel("0 registros")
        self.processed_counter.setStyleSheet("""
            color: #718096;
            font-size: 12px;
        """)
        layout.addWidget(self.processed_counter)

        self.refresh_processed_documents()

        return page

    def refresh_processed_documents(self):

        self.processed_folder_label.setText(
            f"Carpeta de salida: {self.export_dir}"
        )

        # Mostrar advertencia si el registro JSON tuvo fallback
        warning = self.receipt_store.last_warning
        self.processed_warning_label.setText(warning)
        self.processed_warning_label.setVisible(bool(warning))

        status_labels = {
            "exportada": "Exportada",
            "procesada": "Procesada",
            "revision": "Revisar importes",
        }

        combined = []
        linked_note_paths = set()

        for record in self.receipt_store.list_records():
            note_path_str = str(record.get("note_path", "")).strip()
            note_filename = str(record.get("note_filename", "")).strip()
            if note_path_str:
                try:
                    linked_note_paths.add(str(Path(note_path_str).resolve()).lower())
                except OSError:
                    linked_note_paths.add(note_path_str.lower())
            if not note_filename and note_path_str:
                note_filename = Path(note_path_str).name

            raw_status = str(record.get("status", "procesada"))
            total_text = str(record.get("total", "")).strip()
            if total_text:
                total_text = f"S/ {total_text}"

            combined.append({
                "receipt_number": str(record.get("receipt_number", "—")),
                "customer_name": str(record.get("customer_name", "—")),
                "issue_date": str(record.get("issue_date", "—")),
                "total": total_text or "—",
                "status_key": raw_status,
                "status_label": status_labels.get(raw_status, raw_status),
                "note_number": str(record.get("note_number", "")) or "—",
                "filename": note_filename or "—",
                "note_path": note_path_str,
                "source_file": str(record.get("source_file", "")).strip(),
                "is_legacy": False,
            })

        # Añadir PDFs existentes en la carpeta de salida sin vínculo en JSON
        if self.export_dir.exists():
            legacy_files = []
            for path in self.export_dir.glob("*.pdf"):
                if not path.is_file():
                    continue
                try:
                    resolved = str(path.resolve()).lower()
                    if resolved in linked_note_paths:
                        continue
                    legacy_files.append((path, path.stat().st_mtime))
                except OSError:
                    continue

            legacy_files.sort(key=lambda item: item[1], reverse=True)
            for path, _mtime in legacy_files:
                combined.append({
                    "receipt_number": "—",
                    "customer_name": "—",
                    "issue_date": "—",
                    "total": "—",
                    "status_key": "legacy",
                    "status_label": "Sin registro",
                    "note_number": "—",
                    "filename": path.name,
                    "note_path": str(path),
                    "source_file": "",
                    "is_legacy": True,
                })

        self.all_processed_entries = combined
        self._render_processed_table()

    def _render_processed_table(self):

        query = self.processed_search_input.text().strip().lower()
        entries = []

        for entry in getattr(self, "all_processed_entries", []):
            if query:
                haystack = " ".join([
                    entry["receipt_number"],
                    entry["customer_name"],
                    entry["note_number"],
                    entry["status_label"],
                    entry["filename"],
                ]).lower()
                if query not in haystack:
                    continue
            entries.append(entry)

        self.processed_entries = entries
        self.processed_table.setRowCount(len(entries))

        for index, entry in enumerate(entries):
            self.processed_table.setItem(
                index, 0, QTableWidgetItem(str(index + 1))
            )
            self.processed_table.setItem(
                index, 1, QTableWidgetItem(entry["receipt_number"])
            )
            self.processed_table.setItem(
                index, 2, QTableWidgetItem(entry["customer_name"])
            )
            self.processed_table.setItem(
                index, 3, QTableWidgetItem(entry["issue_date"])
            )
            self.processed_table.setItem(
                index, 4, QTableWidgetItem(entry["total"])
            )
            self.processed_table.setItem(
                index, 5, QTableWidgetItem(entry["status_label"])
            )
            self.processed_table.setItem(
                index, 6, QTableWidgetItem(entry["note_number"])
            )
            self.processed_table.setItem(
                index, 7, QTableWidgetItem(entry["filename"])
            )

        exported_count = sum(1 for e in entries if e["status_key"] == "exportada")
        pending_count = sum(
            1 for e in entries if e["status_key"] in {"procesada", "revision"}
        )
        legacy_count = sum(1 for e in entries if e["is_legacy"])

        parts = [f"{len(entries)} registro(s)"]
        detail_parts = []
        if exported_count:
            detail_parts.append(f"{exported_count} exportada(s)")
        if pending_count:
            detail_parts.append(f"{pending_count} pendiente(s)")
        if legacy_count:
            detail_parts.append(f"{legacy_count} sin registro")
        if detail_parts:
            parts.append(f"({', '.join(detail_parts)})")
        if not self.export_dir.exists():
            parts.append("— la carpeta de salida aún no existe")

        self.processed_counter.setText(" ".join(parts))

    def _selected_processed_entry(self, row=None):

        if row is None or isinstance(row, bool):
            selected_rows = self.processed_table.selectionModel().selectedRows()
            if not selected_rows:
                QMessageBox.information(
                    self,
                    "Sin registro seleccionado",
                    "Selecciona una fila de la tabla para abrir el archivo."
                )
                return None
            row = selected_rows[0].row()

        if row < 0 or row >= len(self.processed_entries):
            return None

        return self.processed_entries[row]

    def open_selected_document(self, row=None):

        entry = self._selected_processed_entry(row)
        if entry is None:
            return

        note_path_str = entry.get("note_path", "")
        if not note_path_str:
            QMessageBox.information(
                self,
                "Nota pendiente",
                "Esta boleta fue procesada, pero todavía no tiene una nota de entrega exportada."
            )
            return

        pdf_path = Path(note_path_str)
        if not pdf_path.exists():
            QMessageBox.warning(
                self,
                "Archivo no encontrado",
                f"No se encontró la nota generada:\n\n{pdf_path}"
            )
            return

        QDesktopServices.openUrl(QUrl.fromLocalFile(str(pdf_path)))

    def open_selected_source_pdf(self):

        entry = self._selected_processed_entry()
        if entry is None:
            return

        source_str = entry.get("source_file", "")
        if not source_str:
            QMessageBox.information(
                self,
                "Sin boleta vinculada",
                "Este registro no tiene una boleta PDF original asociada."
            )
            return

        source_path = Path(source_str)
        if not source_path.exists():
            QMessageBox.warning(
                self,
                "Archivo no encontrado",
                f"No se encontró la boleta original:\n\n{source_path}"
            )
            return

        QDesktopServices.openUrl(QUrl.fromLocalFile(str(source_path)))

    def open_export_folder(self):

        if not self.export_dir.exists():
            QMessageBox.information(
                self,
                "Carpeta inexistente",
                f"La carpeta de salida todavía no existe:\n\n{self.export_dir}"
            )
            return

        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.export_dir)))

    def create_settings_page(self):

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(18)

        title = QLabel("Configuración")
        title.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
            color: #263445;
        """)

        description = QLabel(
            "Administra la carpeta de salida, el manejo de duplicados y el "
            "formato de nombre de las notas de entrega."
        )
        description.setStyleSheet("""
            font-size: 13px;
            color: #718096;
        """)

        layout.addWidget(title)
        layout.addWidget(description)

        # Tarjeta principal de configuración editable
        output_card = QFrame()
        output_card.setObjectName("settingsCard")
        output_card.setStyleSheet("""
            QFrame#settingsCard {
                background-color: #FFFFFF;
                border: 1px solid #E5EAF0;
                border-radius: 12px;
            }

            QFrame#settingsCard QLabel {
                background-color: transparent;
                border: none;
            }
        """)

        output_layout = QVBoxLayout(output_card)
        output_layout.setContentsMargins(22, 20, 22, 20)
        output_layout.setSpacing(12)

        output_label = QLabel("Carpeta de salida (notas de entrega)")
        output_label.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #2878C8;
        """)

        input_row = QHBoxLayout()
        input_row.setSpacing(10)

        self.export_dir_input = QLineEdit(str(self.export_dir))
        self.export_dir_input.setPlaceholderText(
            "Ruta de la carpeta de salida..."
        )
        self.export_dir_input.setStyleSheet("""
            QLineEdit {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                padding: 10px 12px;
                color: #263445;
                font-size: 13px;
            }

            QLineEdit:focus {
                border: 1px solid #2878C8;
            }
        """)

        browse_button = QPushButton("Examinar...")
        browse_button.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_button.setStyleSheet("""
            QPushButton {
                background-color: #EDF1F5;
                color: #425466;
                padding: 10px 16px;
                border-radius: 8px;
                text-align: center;
            }

            QPushButton:hover {
                background-color: #DCE3EA;
            }
        """)
        browse_button.clicked.connect(self.browse_export_dir)

        input_row.addWidget(self.export_dir_input, 1)
        input_row.addWidget(browse_button)

        # Política de duplicados
        duplicate_label = QLabel("Política de duplicados al exportar")
        duplicate_label.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #2878C8;
            padding-top: 6px;
        """)

        self.duplicate_policy_combo = QComboBox()
        self.duplicate_policy_combo.addItem(
            "Omitir si ya existe o ya fue exportada", "skip"
        )
        self.duplicate_policy_combo.addItem(
            "Sobrescribir archivo existente", "overwrite"
        )
        self.duplicate_policy_combo.addItem(
            "Crear copia con sufijo numérico (_2, _3...)", "suffix"
        )
        self.duplicate_policy_combo.setStyleSheet("""
            QComboBox {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                padding: 9px 12px;
                color: #263445;
                font-size: 13px;
            }
        """)
        policy_index = self.duplicate_policy_combo.findData(
            self.settings.duplicate_policy
        )
        self.duplicate_policy_combo.setCurrentIndex(
            policy_index if policy_index >= 0 else 0
        )

        # Plantilla de nombre de salida
        template_label = QLabel("Plantilla de nombre de salida (sin extensión)")
        template_label.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #2878C8;
            padding-top: 6px;
        """)

        self.filename_template_input = QLineEdit(self.settings.filename_template)
        self.filename_template_input.setPlaceholderText(DEFAULT_FILENAME_TEMPLATE)
        self.filename_template_input.setStyleSheet("""
            QLineEdit {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                padding: 10px 12px;
                color: #263445;
                font-size: 13px;
            }

            QLineEdit:focus {
                border: 1px solid #2878C8;
            }
        """)
        self.filename_template_input.textChanged.connect(
            self._update_filename_preview
        )

        template_hint = QLabel(
            "Variables disponibles: {CLIENTE}, {FECHA}, {BOLETA}, {NOTA}"
        )
        template_hint.setStyleSheet("font-size: 12px; color: #718096;")

        self.filename_preview_label = QLabel("")
        self.filename_preview_label.setWordWrap(True)
        self.filename_preview_label.setStyleSheet(
            "font-size: 12px; color: #475569;"
        )

        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)

        save_button = QPushButton("Guardar configuración")
        save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        save_button.setStyleSheet("""
            QPushButton {
                background-color: #2878C8;
                color: white;
                padding: 11px 18px;
                border-radius: 8px;
                font-weight: bold;
                text-align: center;
            }

            QPushButton:hover {
                background-color: #1769AA;
            }
        """)
        save_button.clicked.connect(self.save_settings_from_ui)

        restore_button = QPushButton("Restaurar predeterminados")
        restore_button.setCursor(Qt.CursorShape.PointingHandCursor)
        restore_button.setStyleSheet("""
            QPushButton {
                background-color: #EDF1F5;
                color: #425466;
                padding: 11px 16px;
                border-radius: 8px;
                text-align: center;
            }

            QPushButton:hover {
                background-color: #DCE3EA;
            }
        """)
        restore_button.clicked.connect(self.restore_default_settings)

        open_button = QPushButton("Abrir carpeta")
        open_button.setCursor(Qt.CursorShape.PointingHandCursor)
        open_button.setStyleSheet("""
            QPushButton {
                background-color: #EDF1F5;
                color: #425466;
                padding: 11px 16px;
                border-radius: 8px;
                text-align: center;
            }

            QPushButton:hover {
                background-color: #DCE3EA;
            }
        """)
        open_button.clicked.connect(self.open_export_folder)

        actions_row.addWidget(save_button)
        actions_row.addWidget(restore_button)
        actions_row.addWidget(open_button)
        actions_row.addStretch()

        self.settings_status_label = QLabel(self.settings_warning)
        self.settings_status_label.setWordWrap(True)
        self.settings_status_label.setStyleSheet(
            "font-size: 12px; color: #B45309;"
            if self.settings_warning
            else "font-size: 12px; color: #16845B;"
        )

        output_layout.addWidget(output_label)
        output_layout.addLayout(input_row)
        output_layout.addWidget(duplicate_label)
        output_layout.addWidget(self.duplicate_policy_combo)
        output_layout.addWidget(template_label)
        output_layout.addWidget(self.filename_template_input)
        output_layout.addWidget(template_hint)
        output_layout.addWidget(self.filename_preview_label)
        output_layout.addSpacing(4)
        output_layout.addLayout(actions_row)
        output_layout.addWidget(self.settings_status_label)

        layout.addWidget(output_card)

        # Tarjeta informativa de solo lectura
        info_card = QFrame()
        info_card.setObjectName("infoCard")
        info_card.setStyleSheet("""
            QFrame#infoCard {
                background-color: #FFFFFF;
                border: 1px solid #E5EAF0;
                border-radius: 12px;
            }

            QFrame#infoCard QLabel {
                background-color: transparent;
                border: none;
            }
        """)

        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(22, 18, 22, 18)
        info_layout.setSpacing(6)

        info_title = QLabel("Rutas del sistema (solo lectura)")
        info_title.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #263445;
        """)

        for text in (
            f"Carpeta inicial de importación: {DEFAULT_IMPORT_DIR}",
            f"Archivo de correlativo: {self.import_view.counter_path}",
            f"Archivo de configuración: {self.settings_path}",
            f"Registro de boletas: {self.receipts_path}",
        ):
            label = QLabel(text)
            label.setWordWrap(True)
            label.setStyleSheet("font-size: 12px; color: #718096;")
            info_layout.addWidget(label)

        layout.addWidget(info_card)
        layout.addStretch()

        self._update_filename_preview()

        return page

    def _update_filename_preview(self):

        template = self.filename_template_input.text()
        is_valid, message_or_clean = validate_filename_template(template)

        if not is_valid:
            self.filename_preview_label.setText(f"Plantilla inválida: {message_or_clean}")
            self.filename_preview_label.setStyleSheet(
                "font-size: 12px; color: #B91C1C;"
            )
            return

        sample = Receipt(
            receipt_number="EB01-000123",
            issue_date="24/12/2026",
            customer_name="CLIENTE EJEMPLO",
            total=Decimal("25.00"),
        )
        preview = build_output_filename(
            sample,
            template=message_or_clean,
            note_number="NE-000001",
        )
        self.filename_preview_label.setText(f"Vista previa: {preview}")
        self.filename_preview_label.setStyleSheet(
            "font-size: 12px; color: #475569;"
        )

    def browse_export_dir(self):

        initial_dir = self.export_dir_input.text().strip()
        if not initial_dir or not Path(initial_dir).exists():
            initial_dir = str(DEFAULT_EXPORT_DIR.parent)

        selected = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta de salida",
            initial_dir
        )

        if selected:
            self.export_dir_input.setText(selected)
            self.settings_status_label.setText("")

    def save_settings_from_ui(self):

        raw_path = self.export_dir_input.text().strip()
        if not raw_path:
            QMessageBox.warning(
                self,
                "Carpeta inválida",
                "Debes indicar una ruta válida para la carpeta de salida."
            )
            return

        new_dir = Path(raw_path).expanduser()
        if new_dir.exists() and not new_dir.is_dir():
            QMessageBox.warning(
                self,
                "Ruta inválida",
                "La ruta seleccionada corresponde a un archivo, no a una carpeta."
            )
            return

        template_raw = self.filename_template_input.text().strip()
        is_valid_tpl, cleaned_or_error = validate_filename_template(template_raw)
        if not is_valid_tpl:
            QMessageBox.warning(
                self,
                "Plantilla inválida",
                cleaned_or_error
            )
            return

        duplicate_policy = (
            self.duplicate_policy_combo.currentData() or DEFAULT_DUPLICATE_POLICY
        )

        new_settings = AppSettings(
            export_dir=new_dir,
            duplicate_policy=duplicate_policy,
            filename_template=cleaned_or_error,
        )

        try:
            new_dir.mkdir(parents=True, exist_ok=True)
            save_settings(self.settings_path, new_settings)
        except OSError as error:
            QMessageBox.critical(
                self,
                "Error al guardar",
                f"No se pudo guardar la configuración:\n\n{error}"
            )
            return

        self.settings = new_settings
        self.settings_warning = ""
        self.export_dir = new_dir
        self.import_view.apply_settings(new_settings)
        self.export_dir_input.setText(str(new_dir))
        self.filename_template_input.setText(new_settings.filename_template)
        self.refresh_processed_documents()
        self.settings_status_label.setStyleSheet(
            "font-size: 12px; color: #16845B;"
        )
        self.settings_status_label.setText(
            f"Configuración guardada correctamente. Salida: {new_dir}"
        )

    def restore_default_settings(self):

        defaults = AppSettings.default()
        self.export_dir_input.setText(str(defaults.export_dir))
        policy_index = self.duplicate_policy_combo.findData(
            defaults.duplicate_policy
        )
        self.duplicate_policy_combo.setCurrentIndex(
            policy_index if policy_index >= 0 else 0
        )
        self.filename_template_input.setText(defaults.filename_template)
        self.save_settings_from_ui()

    def _sync_settings_ui(self):

        self.export_dir_input.setText(str(self.settings.export_dir))
        policy_index = self.duplicate_policy_combo.findData(
            self.settings.duplicate_policy
        )
        self.duplicate_policy_combo.setCurrentIndex(
            policy_index if policy_index >= 0 else 0
        )
        self.filename_template_input.setText(self.settings.filename_template)
        self._update_filename_preview()

    def change_page(self, index, title):

        self.pages.setCurrentIndex(index)
        self.page_title.setText(title)

        if index == 2:
            self.refresh_processed_documents()
        elif index == 3:
            self._sync_settings_ui()

        for i, button in enumerate(self.navigation_buttons):
            button.setProperty("active", i == index)

            button.style().unpolish(button)
            button.style().polish(button)
            button.update()
