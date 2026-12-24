# 🧺 Lavandería Exprés — Gestor de Notas de Entrega (BEV SUNAT → PDF)

Aplicación de escritorio para Windows desarrollada en **Python + PySide6** que importa Boletas de Venta Electrónica (BEV) de SUNAT en PDF, extrae y valida sus importes con `Decimal`, y genera **notas de entrega** complementarias en formato A4 con numeración correlativa (`NE-XXXXXX`).

> Documento complementario de entrega: **no sustituye** al comprobante electrónico emitido.

---

## ✨ Funcionalidades principales

- **Importación múltiple de BEV:** selección de uno o varios PDFs sin duplicados por ruta (comparación *case-insensitive*).
- **Extracción y validación:** lectura con PyMuPDF, detección de PDFs sin texto útil (ignorando marcadores de página) y comprobación de cantidades, precios, subtotales, redondeo y totales con `Decimal`.
- **Soporte de reglas SUNAT:** manejo de comas de miles, unidades flexibles (`KILOGRAMO`, `KILOGRAMOS`, `KG`, `KGM`, `NIU`, `ZZ`, etc.) y códigos conocidos.
- **Persistencia y deduplicación (`storage.py`):** registro de comprobantes procesados y configuración en JSON con escritura atómica y respaldo `.bak` ante archivos corruptos.
- **Políticas de sobrescritura:** al reemitir (`overwrite`), conserva el `NE-XXXXXX` previo sin consumir un correlativo nuevo.
- **Generación PDF A4:** encabezado fijo, bloque unificado de cliente, moneda alineada a la derecha, cláusula condicional de garantía para lavado al kilo y pie con WhatsApp, Yape/Plin, `Tarjeta Sin Contacto - izipay` y horario.
- **Interfaz de escritorio:** navegación con barra lateral y vistas de Inicio, Importar boletas, Documentos procesados y Configuración.

---

## 🛠️ Stack técnico

| Componente | Tecnología |
|---|---|
| Lenguaje | Python (`3.14.5` en entorno local) |
| Interfaz gráfica | PySide6 |
| Lectura PDF | PyMuPDF (`fitz`) |
| Generación PDF | ReportLab |
| Imágenes | Pillow + soporte de resolución para `sys._MEIPASS` |
| Empaquetado | PyInstaller (`--onefile --windowed`) |
| Control de versiones | Git / GitHub |

---

## 📁 Estructura del proyecto

```text
LavanderiaExpress/
├── main.py
├── AGENTS.md
├── README.md
├── .gitignore
├── requirements.txt
├── requirements-build.txt
├── test_parser.py
├── test_generator.py
├── test_paths.py
├── docs/
│   ├── pdf_inicial.jpeg
│   └── pdf_final.jpeg
└── app/
    ├── config/
    │   └── paths.py
    ├── models/
    │   └── receipt.py
    ├── resources/
    │   ├── lavanderia.ico
    │   ├── logo_lavanderia.webp
    │   ├── Plin_yape_logo.png
    │   ├── pago_sin_contacto_logo.png
    │   └── wsp_logo.png
    ├── services/
    │   ├── pdf_reader.py
    │   ├── pdf_parser.py
    │   ├── pdf_generator.py
    │   └── storage.py
    └── ui/
        ├── main_window.py
        └── import_view.py