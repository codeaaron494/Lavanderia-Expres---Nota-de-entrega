from app.config.paths import (
    DEFAULT_IMPORT_DIR,
    DEFAULT_EXPORT_DIR,
    ensure_export_dir
)

print("CARPETA DE IMPORTACIÓN:")
print(DEFAULT_IMPORT_DIR)

print("\nCARPETA DE EXPORTACIÓN:")
print(DEFAULT_EXPORT_DIR)

print("\nCREANDO CARPETA DE EXPORTACIÓN...")

folder = ensure_export_dir()

print(f"Carpeta preparada: {folder}")
print(f"Existe: {folder.exists()}")