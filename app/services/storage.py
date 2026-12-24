from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import NamedTemporaryFile
import unicodedata

from app.config.paths import DEFAULT_EXPORT_DIR
from app.models.receipt import Receipt, ReceiptItem


SETTINGS_VERSION = 1
RECEIPTS_VERSION = 1

DEFAULT_FILENAME_TEMPLATE = "NE_{CLIENTE}_{FECHA}_{BOLETA}"
DEFAULT_DUPLICATE_POLICY = "skip"
VALID_DUPLICATE_POLICIES = ("skip", "overwrite", "suffix")
VALID_TEMPLATE_PLACEHOLDERS = {"CLIENTE", "FECHA", "BOLETA", "NOTA"}
MAX_FILENAME_STEM_LENGTH = 180

PLACEHOLDER_PATTERN = re.compile(r"\{([^{}]+)\}")


def sanitize_filename(value: str) -> str:
    """Normaliza texto para usarlo de forma segura en nombres de archivo."""
    normalized = unicodedata.normalize("NFKD", str(value))
    ascii_text = "".join(
        character
        for character in normalized
        if not unicodedata.combining(character)
    )
    ascii_text = ascii_text.upper()
    ascii_text = re.sub(r"[^A-Z0-9_-]+", "_", ascii_text)
    ascii_text = re.sub(r"_+", "_", ascii_text)
    return ascii_text.strip("_")


def format_date_for_filename(issue_date: str) -> str:
    """Convierte una fecha DD/MM/YYYY a YYYY-MM-DD para ordenar archivos."""
    for date_format in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(issue_date, date_format).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return sanitize_filename(issue_date)


def validate_filename_template(template: str) -> tuple[bool, str]:
    """Valida que la plantilla solo use placeholders permitidos y texto seguro."""
    cleaned = str(template).strip()
    if not cleaned:
        return False, "La plantilla de nombre no puede estar vacía."

    if cleaned.lower().endswith(".pdf"):
        cleaned = cleaned[:-4].strip()

    if not cleaned:
        return False, "La plantilla debe incluir contenido antes de .pdf."

    # Evitar separadores de ruta y caracteres prohibidos en Windows
    if any(char in cleaned for char in ('\\', '/', ':', '*', '?', '"', '<', '>', '|')):
        return False, "La plantilla contiene caracteres no permitidos para nombres de archivo."

    # Detectar llaves desbalanceadas
    stripped_placeholders = PLACEHOLDER_PATTERN.sub("", cleaned)
    if "{" in stripped_placeholders or "}" in stripped_placeholders:
        return False, "La plantilla tiene llaves '{' o '}' sin cerrar."

    found = PLACEHOLDER_PATTERN.findall(cleaned)
    unknown = sorted({name for name in found if name not in VALID_TEMPLATE_PLACEHOLDERS})
    if unknown:
        allowed = ", ".join(f"{{{k}}}" for k in sorted(VALID_TEMPLATE_PLACEHOLDERS))
        bad = ", ".join(f"{{{k}}}" for k in unknown)
        return False, f"Placeholders no válidos: {bad}. Permitidos: {allowed}."

    return True, cleaned


def build_output_filename(
    receipt: Receipt,
    template: str = DEFAULT_FILENAME_TEMPLATE,
    note_number: str = "",
) -> str:
    """Genera el nombre PDF final aplicando la plantilla con fallback seguro."""
    is_valid, cleaned_template = validate_filename_template(template)
    if not is_valid:
        cleaned_template = DEFAULT_FILENAME_TEMPLATE

    # Regla de negocio: el nombre de salida siempre debe incluir la fecha.
    if "{FECHA}" not in cleaned_template:
        cleaned_template = f"{cleaned_template}_{{FECHA}}"

    context = {
        "CLIENTE": sanitize_filename(receipt.customer_name) or "CLIENTE",
        "FECHA": format_date_for_filename(receipt.issue_date) or "FECHA",
        "BOLETA": sanitize_filename(receipt.receipt_number) or "BOLETA",
        "NOTA": sanitize_filename(note_number) or "NOTA",
    }

    def _replace(match: re.Match) -> str:
        key = match.group(1)
        return context.get(key, "")

    stem = PLACEHOLDER_PATTERN.sub(_replace, cleaned_template)
    stem = sanitize_filename(stem)

    if not stem:
        stem = (
            f"NE_{context['CLIENTE']}_{context['FECHA']}_{context['BOLETA']}"
        )

    if len(stem) > MAX_FILENAME_STEM_LENGTH:
        stem = stem[:MAX_FILENAME_STEM_LENGTH].rstrip("_-")

    return f"{stem}.pdf"


def resolve_suffixed_path(output_path: Path) -> Path:
    """Devuelve una ruta libre añadiendo _2, _3, ... si el archivo ya existe."""
    if not output_path.exists():
        return output_path

    stem = output_path.stem
    suffix = output_path.suffix or ".pdf"
    parent = output_path.parent

    counter = 2
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def _is_valid_json_object(path: Path) -> bool:
    """Comprueba si el archivo contiene un objeto JSON válido."""
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
        return isinstance(data, dict)
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return False


def backup_corrupt_json(path: Path) -> Path | None:
    """
    Crea un respaldo .bak antes de sobrescribir un JSON corrupto.
    Si ya existe <nombre>.bak, agrega marca de tiempo para no pisarlo.
    """
    if not path.is_file():
        return None

    backup_path = path.with_name(f"{path.name}.bak")
    if backup_path.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = path.with_name(f"{path.name}.{timestamp}.bak")

    try:
        shutil.copy2(path, backup_path)
        return backup_path
    except OSError:
        return None


def _load_json_object(path: Path) -> tuple[dict | None, str]:
    """
    Lee un objeto JSON de forma segura.

    Returns:
        (data, warning): data es None si no existe o falló la lectura.
    """
    if not path.exists():
        return None, ""

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as error:
        return (
            None,
            f"No se pudo leer {path.name} ({error}). Se usarán valores predeterminados.",
        )

    if not isinstance(data, dict):
        return (
            None,
            f"El archivo {path.name} no tiene un formato válido. Se usarán valores predeterminados.",
        )

    return data, ""


def _write_json_atomic(
    path: Path,
    payload: dict,
    backup_if_corrupt: bool = True,
) -> None:
    """
    Escribe un archivo JSON de forma atómica usando un temporal en el mismo
    directorio. Si el archivo existente está corrupto, crea respaldo .bak antes
    de reemplazarlo.
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    if backup_if_corrupt and path.is_file() and not _is_valid_json_object(path):
        backup_corrupt_json(path)

    tmp_path = None
    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(path.parent),
            prefix=f".{path.stem}_",
            suffix=".tmp",
            delete=False,
        ) as temp_file:
            tmp_path = Path(temp_file.name)
            json.dump(payload, temp_file, indent=4, ensure_ascii=False)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(tmp_path, path)
    except Exception:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


# Alias públicos reutilizables por otros módulos (p. ej. note_counter.json)
load_json_object = _load_json_object
write_json_atomic = _write_json_atomic


@dataclass
class AppSettings:
    """Preferencias persistentes de la aplicación."""

    export_dir: Path = DEFAULT_EXPORT_DIR
    duplicate_policy: str = DEFAULT_DUPLICATE_POLICY
    filename_template: str = DEFAULT_FILENAME_TEMPLATE
    version: int = SETTINGS_VERSION

    @classmethod
    def default(cls) -> "AppSettings":
        return cls(
            export_dir=DEFAULT_EXPORT_DIR,
            duplicate_policy=DEFAULT_DUPLICATE_POLICY,
            filename_template=DEFAULT_FILENAME_TEMPLATE,
            version=SETTINGS_VERSION,
        )

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "export_dir": str(self.export_dir),
            "duplicate_policy": self.duplicate_policy,
            "filename_template": self.filename_template,
        }


def load_settings(settings_path: Path) -> tuple[AppSettings, str]:
    """Carga settings.json con fallback seguro ante claves faltantes o JSON corrupto."""
    data, warning = _load_json_object(settings_path)
    defaults = AppSettings.default()

    if data is None:
        return defaults, warning

    warnings = []
    if warning:
        warnings.append(warning)

    raw_dir = data.get("export_dir")
    if isinstance(raw_dir, str) and raw_dir.strip():
        export_dir = Path(raw_dir.strip())
    else:
        export_dir = defaults.export_dir

    raw_policy = data.get("duplicate_policy", DEFAULT_DUPLICATE_POLICY)
    if isinstance(raw_policy, str) and raw_policy in VALID_DUPLICATE_POLICIES:
        duplicate_policy = raw_policy
    else:
        duplicate_policy = defaults.duplicate_policy
        if "duplicate_policy" in data:
            warnings.append(
                "Política de duplicados inválida en settings.json; se aplicó 'skip'."
            )

    raw_template = data.get("filename_template", DEFAULT_FILENAME_TEMPLATE)
    if isinstance(raw_template, str):
        is_valid, cleaned_template = validate_filename_template(raw_template)
        if is_valid:
            filename_template = cleaned_template
        else:
            filename_template = defaults.filename_template
            warnings.append(
                "Plantilla de nombre inválida en settings.json; se aplicó la predeterminada."
            )
    else:
        filename_template = defaults.filename_template
        if "filename_template" in data:
            warnings.append(
                "Plantilla de nombre inválida en settings.json; se aplicó la predeterminada."
            )

    settings = AppSettings(
        export_dir=export_dir,
        duplicate_policy=duplicate_policy,
        filename_template=filename_template,
        version=SETTINGS_VERSION,
    )
    return settings, " ".join(warnings)


def save_settings(settings_path: Path, settings: AppSettings) -> None:
    """Guarda settings.json de forma atómica."""
    _write_json_atomic(settings_path, settings.to_dict())


def normalize_receipt_key(receipt_number: str) -> str:
    """Clave normalizada para deduplicación por comprobante."""
    return str(receipt_number).strip().upper()


def _serialize_item(item: ReceiptItem) -> dict:
    return {
        "description": item.description,
        "quantity": str(item.quantity),
        "unit": item.unit,
        "unit_price": str(item.unit_price),
        "amount": str(item.amount),
        "code": item.code,
    }


def _safe_decimal(value: object, fallback: str = "0.00") -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(fallback)


def receipt_from_record(record: dict) -> Receipt:
    """Reconstruye un Receipt desde un registro persistido."""
    items = []
    raw_items = record.get("items", [])
    if isinstance(raw_items, list):
        for raw_item in raw_items:
            if not isinstance(raw_item, dict):
                continue
            items.append(
                ReceiptItem(
                    description=str(raw_item.get("description", "")),
                    quantity=_safe_decimal(raw_item.get("quantity"), "0.00"),
                    unit=str(raw_item.get("unit", "")),
                    unit_price=_safe_decimal(raw_item.get("unit_price"), "0.00"),
                    amount=_safe_decimal(raw_item.get("amount"), "0.00"),
                    code=str(raw_item.get("code", "")),
                )
            )

    return Receipt(
        receipt_number=str(record.get("receipt_number", "")),
        issue_date=str(record.get("issue_date", "")),
        customer_name=str(record.get("customer_name", "")),
        total=_safe_decimal(record.get("total"), "0.00"),
        rounding=_safe_decimal(record.get("rounding"), "0.00"),
        items=items,
        source_file=str(record.get("source_file", "")),
    )


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


class ReceiptStore:
    """Registro persistente local de boletas importadas/procesadas."""

    def __init__(self, store_path: Path):
        self.store_path = Path(store_path)
        self.last_warning = ""
        self.records: dict[str, dict] = {}
        self.reload()

    def reload(self) -> tuple[dict[str, dict], str]:
        """Recarga el archivo JSON con fallback seguro ante corrupción."""
        data, warning = _load_json_object(self.store_path)
        self.last_warning = warning
        self.records = {}

        if data is None:
            return self.records, self.last_warning

        raw_records = data.get("records")
        if not isinstance(raw_records, dict):
            self.last_warning = (
                f"El archivo {self.store_path.name} no contiene una sección "
                "'records' válida. Se iniciará un registro vacío en memoria."
            )
            return self.records, self.last_warning

        for key, value in raw_records.items():
            if not isinstance(value, dict):
                continue
            normalized_key = normalize_receipt_key(
                value.get("receipt_number", key)
            )
            if not normalized_key:
                continue
            self.records[normalized_key] = value

        return self.records, self.last_warning

    def _save(self) -> None:
        if self.store_path.is_file() and self.last_warning:
            backup_corrupt_json(self.store_path)
            self.last_warning = ""
        payload = {
            "version": RECEIPTS_VERSION,
            "records": self.records,
        }
        _write_json_atomic(self.store_path, payload, backup_if_corrupt=False)

    def get_record(self, receipt_number: str) -> dict | None:
        return self.records.get(normalize_receipt_key(receipt_number))

    def list_records(self) -> list[dict]:
        """Devuelve los registros ordenados por última actualización descendente."""
        return sorted(
            self.records.values(),
            key=lambda rec: str(rec.get("updated_at") or rec.get("imported_at") or ""),
            reverse=True,
        )

    def upsert_processed(
        self,
        receipt: Receipt,
        valid: bool,
        source_file: str = "",
    ) -> dict:
        """
        Registra o actualiza una boleta procesada sin perder el vínculo
        de exportación si ya había sido exportada.
        """
        key = normalize_receipt_key(receipt.receipt_number)
        existing = self.records.get(key, {})
        now = _now_iso()

        already_exported = (
            existing.get("status") == "exportada"
            and bool(existing.get("note_number"))
        )

        record = {
            "receipt_number": receipt.receipt_number,
            "issue_date": receipt.issue_date,
            "customer_name": receipt.customer_name,
            "total": str(receipt.total),
            "rounding": str(receipt.rounding),
            "has_weight_service": receipt.has_weight_service,
            "items": [_serialize_item(item) for item in receipt.items],
            "source_file": source_file or receipt.source_file or existing.get("source_file", ""),
            "valid": bool(valid),
            "status": "exportada" if already_exported else ("procesada" if valid else "revision"),
            "imported_at": existing.get("imported_at", now),
            "updated_at": now,
            "exported_at": existing.get("exported_at", "") if already_exported else "",
            "note_number": existing.get("note_number", "") if already_exported else "",
            "note_filename": existing.get("note_filename", "") if already_exported else "",
            "note_path": existing.get("note_path", "") if already_exported else "",
        }

        self.records[key] = record
        self._save()
        return record

    def mark_exported(
        self,
        receipt: Receipt,
        note_number: str,
        note_path: Path,
        source_file: str = "",
    ) -> dict:
        """Marca una boleta como exportada y guarda el vínculo con su nota."""
        key = normalize_receipt_key(receipt.receipt_number)
        existing = self.records.get(key, {})
        now = _now_iso()
        note_path = Path(note_path)

        record = {
            "receipt_number": receipt.receipt_number,
            "issue_date": receipt.issue_date,
            "customer_name": receipt.customer_name,
            "total": str(receipt.total),
            "rounding": str(receipt.rounding),
            "has_weight_service": receipt.has_weight_service,
            "items": [_serialize_item(item) for item in receipt.items],
            "source_file": source_file or receipt.source_file or existing.get("source_file", ""),
            "valid": True,
            "status": "exportada",
            "imported_at": existing.get("imported_at", now),
            "updated_at": now,
            "exported_at": now,
            "note_number": str(note_number),
            "note_filename": note_path.name,
            "note_path": str(note_path),
        }

        self.records[key] = record
        self._save()
        return record
