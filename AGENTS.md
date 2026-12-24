# AGENTS.md — LavanderiaExpress

Guía de contexto y reglas de trabajo para agentes que operen en este repositorio.

## Resumen del proyecto

**Lavandería Exprés** es una aplicación de escritorio para Windows desarrollada en Python con PySide6. Importa boletas electrónicas SUNAT en PDF, extrae y valida sus datos, y genera **notas de entrega** complementarias en formato A4 con numeración correlativa (`NE-000001`).

- **Entorno:** Windows 10/11, PowerShell 5.1, Python `3.14.5` en `.venv`.
- **Idioma:** código, comentarios, docstrings e interfaz están en español.
- **Dependencias de ejecución (`requirements.txt`):** `PySide6==6.12.1`, `PyMuPDF==2.3`, `reportlab==5.2.0`, `Pillow==13.0.0`.
- **Dependencias de compilación (`requirements-build.txt`):** `PyInstaller==6.22.3`.

## Carpetas y archivos intocables

No modificar, mover, sobrescribir ni eliminar:

- `.venv/` — entorno virtual local del proyecto.
- `.idea/` — configuración local de PyCharm.
- `app/resources/logo_lavanderia.webp` — isotipo original usado en la barra lateral, en los PDF generados y empaquetado con PyInstaller.

Además, `app/resources/lavanderia.ico` es el icono del ejecutable y no debe alterarse salvo petición explícita. Por privacidad y control de artefactos, no incluir en git archivos ignorados por `.gitignore` (`*.pdf`, `tests/resultados/`, `notas_generadas/`, `note_counter.json`, `build/`, `dist/`, `*.spec`).

## Arquitectura actual

```text
LavanderiaExpress/
├── main.py                      # Arranque Qt, estilo "Fusion" y paleta clara
├── app/
│   ├── config/
│   │   └── paths.py             # Rutas predeterminadas (Descargas / Documentos)
│   ├── models/
│   │   └── receipt.py           # Dataclasses Receipt y ReceiptItem (Decimal)
│   ├── resources/
│   │   ├── logo_lavanderia.webp # INTOCABLE: logo usado en UI y PDF
│   │   └── lavanderia.ico       # Icono para el ejecutable Windows
│   ├── services/
│   │   ├── pdf_reader.py        # Extracción de texto con PyMuPDF (fitz)
│   │   ├── pdf_parser.py        # Parseo de boletas SUNAT a Receipt
│   │   ├── pdf_generator.py     # Generación de nota de entrega A4 (ReportLab)
│   │   └── storage.py           # Persistencia JSON atómica (settings y registro)
│   └── ui/
│       ├── main_window.py       # Ventana principal, sidebar y QStackedWidget
│       └── import_view.py       # Importación, validación, correlativo y exportación
├── test_parser.py               # Script CLI de prueba de lectura/parseo
├── test_generator.py            # Script CLI de prueba de generación PDF
├── test_paths.py                # Script de verificación de rutas de E/S
├── tests/resultados/            # Salida de test_generator.py (ignorado en git)
├── LavanderiaExpress.spec       # Especificación de PyInstaller (ignorada en git)
├── requirements.txt
└── requirements-build.txt
```

### Responsabilidades por módulo

- **`main.py`**: inicializa `QApplication`, aplica el tema claro (`"Fusion"`, fondo `#F5F8FC`, texto `#263445`, acento `#2878C8`) y muestra `MainWindow`.
- **`app/config/paths.py`**: define `APP_NAME = "LavanderiaExpress"`, `DEFAULT_IMPORT_DIR` (`DownloadLocation`), `DEFAULT_EXPORT_DIR` (`DocumentsLocation/LavanderiaExpress/notas_generadas`) y `ensure_export_dir()`. Las rutas se resuelven al importar el módulo vía `QStandardPaths`.
- **`app/models/receipt.py`**:
  - `ReceiptItem`: `description`, `quantity`, `unit`, `unit_price`, `amount`, `code` (valores numéricos en `Decimal`). Propiedad `is_by_weight` (`code == "LAVKG"` o unidad en `{"KILOGRAMO", "KG"}`).
  - `Receipt`: `receipt_number`, `issue_date`, `customer_name`, `total`, `rounding`, `items`, `source_file`. Propiedad `has_weight_service`.
- **`app/services/pdf_reader.py`**: `extract_pdf_text(pdf_path)` y `has_extractable_text(pdf_path)` mediante `pymupdf` (`fitz`). Concatena cada página con el marcador `--- PÁGINA N ---`.
- **`app/services/pdf_parser.py`**: interpreta el texto extraído con expresiones regulares y análisis por líneas.
  - Códigos conocidos: `KNOWN_CODES = {"LAVESP", "LAVKG", "PLANCHADO", "BOL"}` (incluye caso de código partido `PLANCH` / `ADO`).
  - Extrae número de boleta (`EB\d{2}-\d+`), fecha (`DD/MM/YYYY`), cliente, `Importe Total`, `Monto de Redondeo` opcional y bloques de servicios entre `Importe de Venta` y `Otros Cargos:`.
  - Reconoce la columna de descuento para validar la estructura del bloque, pero no la almacena en `ReceiptItem`.
  - Corrige paréntesis de cierre faltantes en descripciones.
- **`app/services/pdf_generator.py`**: `generate_delivery_note(receipt, output_path, logo_path, note_number)` con ReportLab en página A4.
  - Convierte `logo_lavanderia.webp` a un PNG temporal usando `QImage` (PySide6) dentro de `TemporaryDirectory` antes de incrustarlo en el PDF.
  - Escapa texto dinámico con `html.escape` antes de pasarlo a `Paragraph`.
  - Agrega el aviso de condiciones para lavado al kilo únicamente si `receipt.has_weight_service` es `True`.
- **`app/ui/main_window.py`**: barra lateral fija (`235px`) y `QStackedWidget` con 4 vistas:
  1. `Inicio` (panel de tarjetas de acceso rápido).
  2. `Importar boletas` (`ImportView`, instancia conservada en `self.import_view`).
  3. `Documentos procesados` (placeholder pendiente).
  4. `Configuración` (placeholder pendiente).
- **`app/ui/import_view.py`**: concentra actualmente la vista y la lógica de orquestación:
  - Selección múltiple de PDFs sin duplicados (comparación case-insensitive por ruta).
  - Tabla de 3 columnas (`N.º`, `Nombre del archivo`, `Estado`) con doble clic para ver el detalle de la boleta procesada.
  - Validación de importes: lista de ítems no vacía, `quantity > 0`, `unit_price >= 0`, `amount >= 0` y `subtotal + rounding == total`.
  - Numeración correlativa en `DEFAULT_EXPORT_DIR.parent / "note_counter.json"` (`NE-{n:06d}`); se persiste solo después de generar el PDF sin error.
  - Nombres de salida normalizados (`NE_{CLIENTE}_{YYYY-MM-DD}_{BOLETA}.pdf`), evitando sobrescribir archivos existentes.
  - Apertura de la carpeta de salida mediante `QDesktopServices`.

### Flujo de datos

```text
PDF boleta SUNAT
  → pdf_reader.extract_pdf_text(pdf_path)
  → pdf_parser.extract_receipt_data(text, source_file)
  → Receipt / ReceiptItem
  → Validación de importes (ImportView / test_parser.py)
  → pdf_generator.generate_delivery_note(receipt, output_path, logo_path, note_number)
  → PDF A4 + actualización de note_counter.json (solo en la app)
```

### Rutas de recursos y almacenamiento

- `LOGO_PATH` se resuelve actualmente respecto a `Path(__file__).resolve().parents[2] / "app" / "resources" / "logo_lavanderia.webp"` en `main_window.py` e `import_view.py`. Tener en cuenta compatibilidad con PyInstaller (`sys._MEIPASS` / `--add-data "app/resources/logo_lavanderia.webp;app/resources"`) si se toca la carga de recursos.
- Ubicaciones de usuario en Windows:
  - Importación por defecto: `Descargas`.
  - Exportación por defecto: `Documentos/LavanderiaExpress/notas_generadas`.
  - Correlativo de producción: `Documentos/LavanderiaExpress/note_counter.json`.

## Comandos con `.venv`

### Tests (scripts independientes)

Actualmente el proyecto no usa `pytest` ni tiene una suite `unittest`; las pruebas son scripts CLI en la raíz que reciben la ruta de una boleta PDF (real o anonimizada):

```powershell
# Probar lectura y extracción/validación de datos de una boleta
.venv\Scripts\python.exe test_parser.py "RUTA_DEL_ARCHIVO.pdf"

# Probar generación de nota de entrega (usa NE-PRUEBA-000001; no altera note_counter.json)
# Guarda la salida en tests/resultados/nota_prueba.pdf
.venv\Scripts\python.exe test_generator.py "RUTA_DEL_ARCHIVO.pdf"

# Verificar rutas de importación/exportación (OJO: crea la carpeta de exportación en Documentos)
.venv\Scripts\python.exe test_paths.py
```

### Ejecutar la aplicación

```powershell
.venv\Scripts\python.exe main.py
```

### Compilar ejecutable (PyInstaller)

```powershell
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name LavanderiaExpress --icon "app/resources/lavanderia.ico" --add-data "app/resources/logo_lavanderia.webp;app/resources" main.py
```

## Reglas de negocio

- **Sobrescritura (`overwrite`):** al sobrescribir la nota de entrega de una BEV ya exportada, **conservar el `NE-XXXXXX` previo** de esa boleta sin consumir un nuevo correlativo de `note_counter.json` (solo consumir correlativo nuevo si la BEV no tenía `note_number` previo).
- **Fecha en el nombre de salida:** el nombre de archivo de cada nota de entrega generada debe incluir la fecha (`{FECHA}`, en formato `YYYY-MM-DD`). Si una plantilla personalizada omite `{FECHA}`, se añadirá `_{FECHA}` automáticamente.
- **Respaldo `.bak` ante JSON corrupto:** antes de sobrescribir un archivo JSON de configuración, registro o correlativo (`settings.json`, `processed_receipts.json`, `note_counter.json`) que esté corrupto o ilegible, guardar una copia de respaldo `.bak` para evitar pérdida irreversible de datos.

## Notas para cambios futuros

- Mantener los cálculos monetarios y de cantidades con `Decimal` (no usar `float`).
- Respetar el escape HTML (`html.escape`) al renderizar texto de boletas en `Paragraph` de ReportLab.
- No modificar `note_counter.json` ni usar el contador de producción desde scripts de prueba.
- `app/services/pdf_generator.py` depende de `PySide6.QtGui.QImage` para convertir el `.webp` a `.png` (aunque `Pillow` figura en `requirements.txt`).
- `app/ui/import_view.py` mezcla interfaz Qt con reglas de negocio (correlativo, nombres de archivo y validación); considerar separarlo a servicios solo cuando la tarea lo requiera.
