
from pathlib import Path
from decimal import Decimal
import re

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
    QMenu,
)
from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices

from app.config.paths import (
    DEFAULT_IMPORT_DIR,
    DEFAULT_EXPORT_DIR,
    ensure_export_dir,
)
from app.services.pdf_reader import extract_pdf_text, strip_page_markers
from app.services.pdf_parser import extract_receipt_data
from app.services.pdf_generator import generate_delivery_note, resolve_logo_path
from app.services.storage import (
    AppSettings,
    DEFAULT_DUPLICATE_POLICY,
    DEFAULT_FILENAME_TEMPLATE,
    ReceiptStore,
    build_output_filename as storage_build_output_filename,
    format_date_for_filename as storage_format_date_for_filename,
    load_json_object,
    normalize_receipt_key,
    resolve_suffixed_path,
    sanitize_filename as storage_sanitize_filename,
    write_json_atomic,
)


class ImportView(QWidget):

    records_changed = Signal()

    def __init__(self, settings=None, receipt_store=None):
        super().__init__()

        # Archivos PDF seleccionados
        self.pdf_files = []

        # Boletas procesadas
        self.receipts = {}

        # Resultado de validación de cada boleta
        self.receipt_validity = {}

        # Archivos marcados como duplicados dentro de la lista actual
        self.duplicate_files = set()

        # Ruta del logo (compatible con PyInstaller / sys._MEIPASS)
        self.logo_path = resolve_logo_path()

        # Configuración y registro persistente local
        self.export_dir = DEFAULT_EXPORT_DIR
        self.duplicate_policy = DEFAULT_DUPLICATE_POLICY
        self.filename_template = DEFAULT_FILENAME_TEMPLATE
        self.apply_settings(settings or AppSettings.default())

        self.receipt_store = (
            receipt_store
            if receipt_store is not None
            else ReceiptStore(
                DEFAULT_EXPORT_DIR.parent / "processed_receipts.json"
            )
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

        # Botón quitar fila seleccionada
        self.remove_button = QPushButton("Quitar seleccionada")
        self.remove_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.remove_button.setStyleSheet("""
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
        self.remove_button.clicked.connect(self.remove_selected_rows)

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
        buttons_layout.addWidget(self.remove_button)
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

        self.table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.table.customContextMenuRequested.connect(
            self.show_table_context_menu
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
        seen_receipt_numbers = {}
        store_changed = False
        self.duplicate_files.clear()

        for index, pdf_path in enumerate(self.pdf_files):

            file_key = str(pdf_path)

            # Evitar conservar información antigua si falla
            self.receipts.pop(file_key, None)
            self.receipt_validity.pop(file_key, None)

            try:
                # 1. Extraer texto del PDF
                extracted_text = extract_pdf_text(pdf_path)

                if not strip_page_markers(extracted_text).strip():
                    raise ValueError(
                        "El PDF no contiene texto detectable."
                    )

                # 2. Interpretar los datos de la boleta
                receipt = extract_receipt_data(
                    extracted_text,
                    source_file=file_key
                )

                # 3. Guardar la boleta procesada en memoria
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

                # 6. Detectar duplicados por comprobante en la lista actual
                receipt_key = normalize_receipt_key(receipt.receipt_number)
                duplicate_of = seen_receipt_numbers.get(receipt_key)
                existing_record = self.receipt_store.get_record(
                    receipt.receipt_number
                )
                already_exported_note = ""
                if (
                    existing_record
                    and existing_record.get("status") == "exportada"
                    and existing_record.get("note_number")
                ):
                    already_exported_note = str(existing_record["note_number"])

                if duplicate_of is not None:
                    self.duplicate_files.add(file_key)
                    self.receipt_validity[file_key] = False
                    status = "Duplicada en lista"
                else:
                    seen_receipt_numbers[receipt_key] = pdf_path.name
                    self.receipt_validity[file_key] = amounts_valid
                    if not amounts_valid:
                        status = "Revisar importes"
                    elif already_exported_note:
                        status = f"Ya exportada ({already_exported_note})"
                    else:
                        status = "Procesada correctamente"

                    try:
                        self.receipt_store.upsert_processed(
                            receipt,
                            amounts_valid,
                            source_file=file_key,
                        )
                        store_changed = True
                    except OSError:
                        pass

                self.table.setItem(
                    index,
                    2,
                    QTableWidgetItem(status)
                )

                # 7. Preparar información de la boleta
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

                if duplicate_of is not None:
                    validation_text = f"DUPLICADA (mismo comprobante que {duplicate_of})"
                elif amounts_valid:
                    validation_text = "Correcta"
                else:
                    validation_text = "REQUIERE REVISIÓN"

                report.extend([
                    f"Subtotal: S/ {subtotal:.2f}",
                    f"Redondeo: S/ {receipt.rounding:.2f}",
                    f"TOTAL: S/ {receipt.total:.2f}",
                    (
                        "Lavado al kilo: "
                        f"{'Sí' if receipt.has_weight_service else 'No'}"
                    ),
                    f"Validación: {validation_text}",
                ])

                if already_exported_note:
                    report.append(
                        f"Registro previo: ya exportada como {already_exported_note}"
                    )

                report.extend([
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

        if store_changed:
            self.records_changed.emit()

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

            elif file_key in self.duplicate_files:
                status = "Duplicada en lista"

            elif not self.receipt_validity.get(file_key, False):
                status = "Revisar importes"

            else:
                receipt = self.receipts[file_key]
                existing_record = self.receipt_store.get_record(
                    receipt.receipt_number
                )
                if (
                    existing_record
                    and existing_record.get("status") == "exportada"
                    and existing_record.get("note_number")
                ):
                    status = f"Ya exportada ({existing_record['note_number']})"
                else:
                    status = "Procesada correctamente"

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

    def _max_recorded_note_number(self) -> int:
        max_number = 0
        pattern = re.compile(r"^NE-(\d+)$", re.IGNORECASE)
        for record in self.receipt_store.list_records():
            match = pattern.fullmatch(str(record.get("note_number", "")).strip())
            if match:
                value = int(match.group(1))
                if value > max_number:
                    max_number = value
        return max_number

    def get_next_note_number(self):

        if not self.counter_path.exists():
            last_number = self._max_recorded_note_number()

        else:
            data, warning = load_json_object(self.counter_path)
            if data is None or warning:
                last_number = self._max_recorded_note_number()
            else:
                try:
                    last_number = int(data.get("last_number", 0))
                except (ValueError, TypeError):
                    last_number = self._max_recorded_note_number()

                if last_number < 0:
                    last_number = self._max_recorded_note_number()

        next_number = last_number + 1

        return next_number, f"NE-{next_number:06d}"

    def save_note_number(self, number):

        data = {
            "last_number": int(number)
        }

        # Escritura atómica con respaldo .bak si note_counter.json estaba corrupto
        write_json_atomic(self.counter_path, data, backup_if_corrupt=True)

    # ---------------------------------------------------------
    # PREPARAR NOMBRES DE ARCHIVO
    # ---------------------------------------------------------

    @staticmethod
    def sanitize_filename(value):

        return storage_sanitize_filename(value)

    @staticmethod
    def format_date_for_filename(issue_date):

        return storage_format_date_for_filename(issue_date)

    def build_output_filename(self, receipt, note_number=""):

        return storage_build_output_filename(
            receipt,
            template=self.filename_template,
            note_number=note_number,
        )

    def apply_settings(self, settings):

        self.export_dir = Path(settings.export_dir)
        self.duplicate_policy = settings.duplicate_policy
        self.filename_template = settings.filename_template

    def set_export_dir(self, directory):

        self.export_dir = Path(directory)

    def _prepare_export_dir(self):

        if self.export_dir == DEFAULT_EXPORT_DIR:
            return ensure_export_dir()

        self.export_dir.mkdir(
            parents=True,
            exist_ok=True
        )
        return self.export_dir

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
                    (row, pdf_path, receipt)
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
        self.logo_path = resolve_logo_path(self.logo_path)
        if not self.logo_path.exists():

            QMessageBox.critical(
                self,
                "Logo no encontrado",
                f"No se encontró el logo de la lavandería:\n\n"
                f"{self.logo_path}"
            )
            return

        try:
            export_dir = self._prepare_export_dir()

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

        for row, pdf_path, receipt in selected_receipts:

            existing_record = self.receipt_store.get_record(
                receipt.receipt_number
            )
            previous_note_number = ""
            if existing_record and existing_record.get("note_number"):
                previous_note_number = str(
                    existing_record.get("note_number", "")
                ).strip()

            # Regla de negocio: en overwrite, conservar el NE-XXXXXX previo
            # de la BEV sin consumir un correlativo nuevo.
            consume_new_counter = True
            number = None

            if self.duplicate_policy == "overwrite" and previous_note_number:
                note_number = previous_note_number
                consume_new_counter = False
            else:
                try:
                    number, note_number = self.get_next_note_number()
                except Exception as error:
                    errors.append(
                        f"{pdf_path.name}: no se pudo obtener el correlativo ({error})"
                    )
                    continue

            filename = self.build_output_filename(
                receipt,
                note_number=note_number,
            )
            output_path = export_dir / filename

            # Aplicar política de duplicados configurada
            if self.duplicate_policy == "skip":
                if output_path.exists():
                    skipped_files.append(
                        f"{filename} (ya existe)"
                    )
                    continue

                if (
                    existing_record
                    and existing_record.get("status") == "exportada"
                ):
                    linked_path = str(existing_record.get("note_path", "")).strip()
                    if linked_path and Path(linked_path).exists():
                        skipped_files.append(
                            f"{receipt.receipt_number} "
                            f"(ya exportada como {existing_record.get('note_number', '')})"
                        )
                        continue

            elif self.duplicate_policy == "suffix" and output_path.exists():
                output_path = resolve_suffixed_path(output_path)
                filename = output_path.name

            try:
                generate_delivery_note(
                    receipt=receipt,
                    output_path=output_path,
                    logo_path=self.logo_path,
                    note_number=note_number
                )

                # Guardar el correlativo solo si se consumió uno nuevo
                # y después de generar correctamente el documento
                if consume_new_counter and number is not None:
                    self.save_note_number(number)

                # Registrar vínculo persistente con la nota generada
                try:
                    self.receipt_store.mark_exported(
                        receipt=receipt,
                        note_number=note_number,
                        note_path=output_path,
                        source_file=str(pdf_path),
                    )
                except OSError as store_error:
                    errors.append(
                        f"{pdf_path.name}: nota creada pero no se actualizó el registro ({store_error})"
                    )

                self.table.setItem(
                    row,
                    2,
                    QTableWidgetItem(f"Exportada ({note_number})")
                )

                generated_files.append(
                    (filename, note_number)
                )

            except Exception as error:

                errors.append(
                    f"{pdf_path.name}: {error}"
                )

        if generated_files:
            self.records_changed.emit()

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
    # QUITAR FILAS Y MENÚ CONTEXTUAL
    # ---------------------------------------------------------

    def remove_selected_rows(self):

        selected_rows = sorted(
            {
                index.row()
                for index in self.table.selectionModel().selectedRows()
            },
            reverse=True
        )

        if not selected_rows:
            QMessageBox.warning(
                self,
                "Sin filas seleccionadas",
                "Selecciona una o varias filas de la tabla "
                "para quitarlas de la lista."
            )
            return

        for row in selected_rows:
            if 0 <= row < len(self.pdf_files):
                removed_path = self.pdf_files.pop(row)
                file_key = str(removed_path)
                self.receipts.pop(file_key, None)
                self.receipt_validity.pop(file_key, None)
                self.duplicate_files.discard(file_key)

        self.update_table()

    def show_table_context_menu(self, position):

        item = self.table.itemAt(position)

        if item is None:
            return

        row = item.row()

        selected_rows = {
            index.row()
            for index in self.table.selectionModel().selectedRows()
        }

        if row not in selected_rows:
            self.table.selectRow(row)
            selected_rows = {row}

        pdf_path = self.pdf_files[row]
        file_key = str(pdf_path)

        menu = QMenu(self)

        detail_action = menu.addAction("Ver detalle de la boleta")
        detail_action.setEnabled(file_key in self.receipts)

        open_location_action = menu.addAction(
            "Abrir ubicación del archivo"
        )
        open_location_action.setEnabled(pdf_path.parent.exists())

        menu.addSeparator()

        generate_action = menu.addAction(
            "Generar nota(s) de entrega"
        )

        remove_label = (
            "Quitar filas seleccionadas"
            if len(selected_rows) > 1
            else "Quitar fila seleccionada"
        )
        remove_action = menu.addAction(remove_label)

        chosen_action = menu.exec(
            self.table.viewport().mapToGlobal(position)
        )

        if chosen_action == detail_action:
            self.show_selected_receipt(row, 0)

        elif chosen_action == open_location_action:
            QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(pdf_path.parent))
            )

        elif chosen_action == generate_action:
            self.generate_notes()

        elif chosen_action == remove_action:
            self.remove_selected_rows()

    # ---------------------------------------------------------
    # LIMPIAR LISTA
    # ---------------------------------------------------------

    def clear_files(self):

        self.pdf_files.clear()
        self.receipts.clear()
        self.receipt_validity.clear()
        self.duplicate_files.clear()

        self.update_table()
