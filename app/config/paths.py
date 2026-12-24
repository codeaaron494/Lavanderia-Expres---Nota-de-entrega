
from pathlib import Path
from PySide6.QtCore import QStandardPaths


# =========================================================
# CONFIGURACIÓN GENERAL DE RUTAS
# =========================================================

APP_NAME = "LavanderiaExpress"


# =========================================================
# CARPETA PREDETERMINADA PARA IMPORTAR BOLETAS
# =========================================================

downloads_location = QStandardPaths.writableLocation(
    QStandardPaths.StandardLocation.DownloadLocation
)

DEFAULT_IMPORT_DIR = Path(downloads_location)


# =========================================================
# CARPETA PREDETERMINADA PARA EXPORTAR NOTAS DE ENTREGA
# =========================================================

documents_location = QStandardPaths.writableLocation(
    QStandardPaths.StandardLocation.DocumentsLocation
)

DEFAULT_EXPORT_DIR = (
    Path(documents_location)
    / APP_NAME
    / "notas_generadas"
)


# =========================================================
# PREPARAR CARPETA DE EXPORTACIÓN
# =========================================================

def ensure_export_dir():
    """
    Crea la carpeta de exportación si todavía no existe.

    Returns:
        Path: Ruta de la carpeta de notas generadas.
    """

    DEFAULT_EXPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    return DEFAULT_EXPORT_DIR