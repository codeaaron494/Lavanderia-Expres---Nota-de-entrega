
from pathlib import Path
from decimal import Decimal
from datetime import datetime
import json
import re
import unicodedata

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
    QHeaderView,
    QDialog,
    QTextEdit,
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices

from app.config.paths import (
    DEFAULT_IMPORT_DIR,
    DEFAULT_EXPORT_DIR,
    ensure_export_dir,
)
from app.services.pdf_reader import extract_pdf_text
from app.services.pdf_parser import extract_receipt_data
from app.services.pdf_generator import generate_delivery_note


class ImportView(QWidget):

    def __init__(self):
        super().__init__()

        # Archivos PDF seleccionados
        self.pdf_files = []

        # Boletas procesadas
        self.receipts = {}

        # Resultado de validación de cada boleta
        self.receipt_validity = {}

        # Ruta del logo
        self.logo_path = (
            Path(__file__).resolve().parents[2]
            / "app"
            / "resources"
            / "logo_lavanderia.webp"
        )

        # Archivo que conserva el correlativo NE
        self.counter_path = (
            DEFAULT_EXPORT_DIR.parent
            / "note_counter.json"
        )

        self.create_interface()

    # ---------------------------------------------------------
    # INTERFAZ PRINCIPAL
    # ---------------------------------------------------------

    def create_interface(self):

        layout = QVBoxLayout(self)
        layout.setSpacing(18)

        # Encabezado
        title = QLabel("Importar boletas SUNAT")
        title.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
            color: #263445;
        """)

        description = QLabel(
            "Selecciona uno o varios archivos PDF para comenzar "
            "el procesamiento."
        )
        description.setStyleSheet("""
            font-size: 13px;
            color: #718096;
        """)

        layout.addWidget(title)
        layout.addWidget(description)

        # Área de botones
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)

        # Botón importar
        self.import_button = QPushButton("+ Seleccionar archivos PDF")
        self.import_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.import_button.setStyleSheet("""
            QPushButton {
                background-color: #2878C8;
                color: white;
                padding: 12px 18px;
                border-radius: 8px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #1769AA;
            }
        """)
        self.import_button.clicked.connect(self.select_files)

        # Botón limpiar
        self.clear_button = QPushButton("Limpiar lista")
        self.clear_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: #EDF1F5;
                color: #425466;
                padding: 12px 16px;
                border-radius: 8px;
            }

            QPushButton:hover {
                background-color: #DCE3EA;
            }
        """)
        self.clear_button.clicked.connect(self.clear_files)

        # Botón comprobar lectura
        self.read_button = QPushButton("Comprobar lectura")
        self.read_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.read_button.setStyleSheet("""
            QPushButton {
                background-color: #2878C8;
                color: white;
                padding: 12px 18px;
                border-radius: 8px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #1769AA;
            }
        """)
        self.read_button.clicked.connect(self.read_files)

        # Botón generar notas
        self.generate_button = QPushButton(
            "Generar notas de entrega"
        )
        self.generate_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.generate_button.setStyleSheet("""
            QPushButton {
                background-color: #16845B;
                color: white;
                padding: 12px 18px;
                border-radius: 8px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #116B49;
            }
        """)
        self.generate_button.clicked.connect(
            self.generate_notes
        )

        buttons_layout.addWidget(self.import_button)
        buttons_layout.addWidget(self.clear_button)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.read_button)
        buttons_layout.addWidget(self.generate_button)

        layout.addLayout(buttons_layout)

        # Tabla de archivos
        self.table = QTableWidget()

        self.table.verticalHeader().setVisible(False)

        self.table.setColumnCount(3)

        self.table.setHorizontalHeaderLabels([
            "N.º",
            "Nombre del archivo",
            "Estado"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch
        )

        self.table.setColumnWidth(0, 65)
        self.table.setColumnWidth(2, 180)

        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QTableWidget.SelectionMode.ExtendedSelection
        )

        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.table.cellDoubleClicked.connect(
            self.show_selected_receipt
        )

        self.table.setStyleSheet("""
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

        layout.addWidget(self.table)

        # Contador
        self.counter = QLabel("0 archivos seleccionados")
        self.counter.setStyleSheet("""
            color: #718096;
            font-size: 12px;
        """)

        layout.addWidget(self.counter)

    # ---------------------------------------------------------
    # LECTURA Y VALIDACIÓN DE BOLETAS
    # ---------------------------------------------------------

    def read_files(self):

        if not self.pdf_files:
            QMessageBox.warning(
                self,
                "Sin documentos",
                "Primero debes seleccionar uno o varios PDF."
            )
            return

        results = []

        for index, pdf_path in enumerate(self.pdf_files):

            file_key = str(pdf_path)

            # Evitar conservar información antigua si falla
            self.receipts.pop(file_key, None)
            self.receipt_validity.pop(file_key, None)

            try:
                # 1. Extraer texto del PDF
                extracted_text = extract_pdf_text(pdf_path)

                if not extracted_text.strip():
                    raise ValueError(
                        "El PDF no contiene texto detectable."
                    )

                # 2. Interpretar los datos de la boleta
                receipt = extract_receipt_data(
                    extracted_text,
                    source_file=file_key
                )

                # 3. Guardar la boleta procesada
                self.receipts[file_key] = receipt

                # 4. Calcular subtotal
                subtotal = sum(
                    (item.amount for item in receipt.items),
                    Decimal("0.00")
                )

                # 5. Validar importes
                amounts_valid = (
                    bool(receipt.items)
                    and all(
                        item.quantity > 0
                        and item.unit_price >= 0
                        and item.amount >= 0
                        for item in receipt.items
                    )
                    and subtotal + receipt.rounding == receipt.total
                )

                self.receipt_validity[file_key] = amounts_valid

                status = (
                    "Procesada correctamente"
                    if amounts_valid
                    else "Revisar importes"
                )

                self.table.setItem(
                    index,
                    2,
                    QTableWidgetItem(status)
                )

                # 6. Preparar información de la boleta
                report = [
                    f"BOLETA: {receipt.receipt_number}",
                    f"CLIENTE: {receipt.customer_name}",
                    f"FECHA: {receipt.issue_date}",
                    "",
                    "SERVICIOS:"
                ]

                for item in receipt.items:

                    report.extend([
                        f"  Descripción: {item.description}",
                        f"  Cantidad: {item.quantity} {item.unit}",
                        f"  Precio unitario: S/ {item.unit_price:.2f}",
                        f"  Importe: S/ {item.amount:.2f}",
                        ""
                    ])

                report.extend([
                    f"Subtotal: S/ {subtotal:.2f}",
                    f"Redondeo: S/ {receipt.rounding:.2f}",
                    f"TOTAL: S/ {receipt.total:.2f}",
                    (
                        "Lavado al kilo: "
                        f"{'Sí' if receipt.has_weight_service else 'No'}"
                    ),
                    (
                        "Validación: "
                        f"{'Correcta' if amounts_valid else 'REQUIERE REVISIÓN'}"
                    ),
                    "",
                    "=" * 60,
                    ""
                ])

                results.append(
                    f"ARCHIVO: {pdf_path.name}\n\n"
                    + "\n".join(report)
                )

            except Exception as error:

                self.receipt_validity[file_key] = False

                self.table.setItem(
                    index,
                    2,
                    QTableWidgetItem("Error de análisis")
                )

                results.append(
                    f"ARCHIVO: {pdf_path.name}\n"
                    f"ERROR: {error}\n"
                    f"\n{'=' * 60}\n"
                )

        # 7. Mostrar resultados
        dialog = QDialog(self)
        dialog.setWindowTitle(
            "Resultados del análisis de boletas"
        )
        dialog.resize(750, 600)

        dialog_layout = QVBoxLayout(dialog)

        preview = QTextEdit()
        preview.setReadOnly(True)
        preview.setPlainText("\n".join(results))

        dialog_layout.addWidget(preview)

        close_button = QPushButton("Cerrar")
        close_button.clicked.connect(dialog.accept)

        dialog_layout.addWidget(close_button)

        dialog.exec()

    # ---------------------------------------------------------
    # CONSULTAR UNA BOLETA
    # ---------------------------------------------------------

    def show_selected_receipt(self, row, column):

        if row < 0 or row >= len(self.pdf_files):
            return

        pdf_path = self.pdf_files[row]

        receipt = self.receipts.get(str(pdf_path))

        if receipt is None:
            QMessageBox.information(
                self,
                "Boleta no procesada",
                "Primero debes comprobar la lectura de esta boleta."
            )
            return

        details = [
            f"BOLETA: {receipt.receipt_number}",
            f"CLIENTE: {receipt.customer_name}",
            f"FECHA: {receipt.issue_date}",
            "",
            "SERVICIOS:"
        ]

        subtotal = sum(
            (item.amount for item in receipt.items),
            Decimal("0.00")
        )

        for item in receipt.items:

            details.extend([
                "",
                f"Descripción: {item.description}",
                f"Cantidad: {item.quantity} {item.unit}",
                f"Precio unitario: S/ {item.unit_price:.2f}",
                f"Importe: S/ {item.amount:.2f}"
            ])

        details.extend([
            "",
            f"Subtotal: S/ {subtotal:.2f}",
            f"Redondeo: S/ {receipt.rounding:.2f}",
            f"TOTAL: S/ {receipt.total:.2f}",
            (
                "Lavado al kilo: "
                f"{'Sí' if receipt.has_weight_service else 'No'}"
            ),
            (
                "Validación: "
                f"{'Correcta' if self.receipt_validity.get(str(pdf_path), False) else 'REQUIERE REVISIÓN'}"
            )
        ])

        dialog = QDialog(self)

        dialog.setWindowTitle(
            f"Boleta {receipt.receipt_number}"
        )

        dialog.resize(600, 500)

        dialog_layout = QVBoxLayout(dialog)

        preview = QTextEdit()
        preview.setReadOnly(True)
        preview.setPlainText("\n".join(details))

        dialog_layout.addWidget(preview)

        close_button = QPushButton("Cerrar")
        close_button.clicked.connect(dialog.accept)

        dialog_layout.addWidget(close_button)

        dialog.exec()

    # ---------------------------------------------------------
    # SELECCIONAR ARCHIVOS
    # ---------------------------------------------------------

    def select_files(self):

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar boletas SUNAT",
            str(DEFAULT_IMPORT_DIR),
            "Archivos PDF (*.pdf)"
        )

        if not files:
            return

        existing_paths = {
            str(path).lower()
            for path in self.pdf_files
        }

        for file in files:

            path = Path(file)
            file_key = str(path).lower()

            if file_key not in existing_paths:

                self.pdf_files.append(path)
                existing_paths.add(file_key)

        self.update_table()

    # ---------------------------------------------------------
    # ACTUALIZAR TABLA
    # ---------------------------------------------------------

    def update_table(self):

        self.table.setRowCount(len(self.pdf_files))

        for index, path in enumerate(self.pdf_files):

            file_key = str(path)

            self.table.setItem(
                index,
                0,
                QTableWidgetItem(str(index + 1))
            )

            self.table.setItem(
                index,
                1,
                QTableWidgetItem(path.name)
            )

            if file_key not in self.receipts:
                status = "Pendiente de lectura"

            elif self.receipt_validity.get(file_key, False):
                status = "Procesada correctamente"

            else:
                status = "Revisar importes"

            self.table.setItem(
                index,
                2,
                QTableWidgetItem(status)
            )

        self.counter.setText(
            f"{len(self.pdf_files)} archivos seleccionados"
        )

    # ---------------------------------------------------------
    # CORRELATIVO DE NOTAS DE ENTREGA
    # ---------------------------------------------------------

    def get_next_note_number(self):

        if not self.counter_path.exists():
            last_number = 0

        else:
            with open(
                self.counter_path,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)
                last_number = int(data.get("last_number", 0))

        next_number = last_number + 1

        return next_number, f"NE-{next_number:06d}"

    def save_note_number(self, number):

        self.counter_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        data = {
            "last_number": number
        }

        with open(
            self.counter_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                data,
                file,
                indent=4
            )

    # ---------------------------------------------------------
    # PREPARAR NOMBRES DE ARCHIVO
    # ---------------------------------------------------------

    @staticmethod
    def sanitize_filename(value):

        value = unicodedata.normalize(
            "NFKD",
            str(value)
        )

        value = "".join(
            character
            for character in value
            if not unicodedata.combining(character)
        )

        value = value.upper()
        value = re.sub(r"[^A-Z0-9_-]+", "_", value)
        value = re.sub(r"_+", "_", value)

        return value.strip("_")

    @staticmethod
    def format_date_for_filename(issue_date):

        date_formats = [
            "%d/%m/%Y",
            "%Y-%m-%d",
            "%d-%m-%Y"
        ]

        for date_format in date_formats:

            try:
                parsed_date = datetime.strptime(
                    issue_date,
                    date_format
                )

                return parsed_date.strftime("%Y-%m-%d")

            except ValueError:
                continue

        return ImportView.sanitize_filename(issue_date)

    def build_output_filename(self, receipt):

        customer = self.sanitize_filename(
            receipt.customer_name
        )

        issue_date = self.format_date_for_filename(
            receipt.issue_date
        )

        receipt_number = self.sanitize_filename(
            receipt.receipt_number
        )

        filename = (
            f"NE_{customer}_"
            f"{issue_date}_"
            f"{receipt_number}.pdf"
        )

        return filename

    # ---------------------------------------------------------
    # GENERAR NOTAS DE ENTREGA
    # ---------------------------------------------------------

    def generate_notes(self):

        # 1. Verificar selección
        selected_rows = sorted({
            index.row()
            for index in self.table.selectionModel().selectedRows()
        })

        if not selected_rows:
            QMessageBox.warning(
                self,
                "Sin boletas seleccionadas",
                "Selecciona una o varias boletas de la tabla "
                "para generar sus notas de entrega."
            )
            return

        # 2. Validar todas las boletas seleccionadas
        selected_receipts = []
        invalid_files = []

        for row in selected_rows:

            pdf_path = self.pdf_files[row]
            file_key = str(pdf_path)

            receipt = self.receipts.get(file_key)

            if (
                receipt is None
                or not self.receipt_validity.get(file_key, False)
            ):
                invalid_files.append(pdf_path.name)

            else:
                selected_receipts.append(
                    (pdf_path, receipt)
                )

        if invalid_files:

            files_text = "\n".join(
                f"• {name}"
                for name in invalid_files
            )

            QMessageBox.warning(
                self,
                "Boletas pendientes de revisión",
                "No se pueden generar las notas porque "
                "algunas boletas no están procesadas correctamente:\n\n"
                f"{files_text}\n\n"
                "Comprueba nuevamente su lectura."
            )
            return

        # 3. Verificar recursos necesarios
        if not self.logo_path.exists():

            QMessageBox.critical(
                self,
                "Logo no encontrado",
                f"No se encontró el logo de la lavandería:\n\n"
                f"{self.logo_path}"
            )
            return

        try:
            export_dir = ensure_export_dir()

        except Exception as error:

            QMessageBox.critical(
                self,
                "Error de exportación",
                f"No se pudo preparar la carpeta de salida:\n\n"
                f"{error}"
            )
            return

        # 4. Generar una nota por boleta
        generated_files = []
        skipped_files = []
        errors = []

        for pdf_path, receipt in selected_receipts:

            filename = self.build_output_filename(receipt)
            output_path = export_dir / filename

            # Evitar sobrescribir notas existentes
            if output_path.exists():

                skipped_files.append(
                    f"{filename} (ya existe)"
                )
                continue

            try:
                number, note_number = self.get_next_note_number()

                generate_delivery_note(
                    receipt=receipt,
                    output_path=output_path,
                    logo_path=self.logo_path,
                    note_number=note_number
                )

                # Guardar el correlativo solo después
                # de generar correctamente el documento
                self.save_note_number(number)

                generated_files.append(
                    (filename, note_number)
                )

            except Exception as error:

                errors.append(
                    f"{pdf_path.name}: {error}"
                )

        # 5. Mostrar resultado con ventana mejorada
        self.show_generation_result(
            generated_files,
            skipped_files,
            errors,
            export_dir
        )

    # ---------------------------------------------------------
    # VENTANA DE RESULTADOS DE GENERACIÓN
    # ---------------------------------------------------------

    def show_generation_result(
        self,
        generated_files,
        skipped_files,
        errors,
        export_dir
    ):

        dialog = QMessageBox(self)

        # Caso 1: Todos los documentos ya existían
        if skipped_files and not generated_files and not errors:

            dialog.setWindowTitle(
                "Nota de entrega existente"
            )

            dialog.setIcon(
                QMessageBox.Icon.Warning
            )

            dialog.setText(
                "<b>Esta nota de entrega ya fue generada.</b>"
            )

            dialog.setInformativeText(
                "No se creó un documento nuevo para evitar "
                "duplicar la nota existente.\n\n"
                "Puedes consultar el documento en la carpeta "
                "de notas generadas."
            )

        # Caso 2: Hubo errores
        elif errors:

            dialog.setWindowTitle(
                "Generación con observaciones"
            )

            dialog.setIcon(
                QMessageBox.Icon.Warning
            )

            dialog.setText(
                "<b>El proceso terminó con algunas observaciones.</b>"
            )

            dialog.setInformativeText(
                f"Notas generadas: {len(generated_files)}\n"
                f"Archivos omitidos: {len(skipped_files)}\n"
                f"Errores: {len(errors)}"
            )

        # Caso 3: Generación exitosa
        else:

            dialog.setWindowTitle(
                "Generación completada"
            )

            dialog.setIcon(
                QMessageBox.Icon.Information
            )

            dialog.setText(
                "<b>¡Notas de entrega generadas correctamente!</b>"
            )

            dialog.setInformativeText(
                f"Se generaron {len(generated_files)} "
                "nota(s) de entrega."
            )

        # Preparar información detallada
        details = []

        if generated_files:

            details.append("NOTAS GENERADAS:")

            for filename, note_number in generated_files:

                details.append(
                    f"• {filename} ({note_number})"
                )

        if skipped_files:

            details.extend([
                "",
                "ARCHIVOS OMITIDOS:"
            ])

            for filename in skipped_files:

                details.append(
                    f"• {filename}"
                )

        if errors:

            details.extend([
                "",
                "ERRORES:"
            ])

            for error in errors:

                details.append(
                    f"• {error}"
                )

        details.extend([
            "",
            "CARPETA DE DESTINO:",
            str(export_dir)
        ])

        dialog.setDetailedText(
            "\n".join(details)
        )

        # Botones personalizados
        open_button = dialog.addButton(
            "Abrir carpeta",
            QMessageBox.ButtonRole.ActionRole
        )

        close_button = dialog.addButton(
            QMessageBox.StandardButton.Close
        )

        dialog.setDefaultButton(close_button)

        dialog.exec()

        # Abrir carpeta si el usuario lo solicita
        if dialog.clickedButton() == open_button:

            QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(export_dir))
            )

        # Si se generaron documentos nuevos,
        # abrir automáticamente la carpeta
        elif generated_files:

            QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(export_dir))
            )

    # ---------------------------------------------------------
    # LIMPIAR LISTA
    # ---------------------------------------------------------

    def clear_files(self):

        self.pdf_files.clear()
        self.receipts.clear()
        self.receipt_validity.clear()

        self.update_table()
