
import re
from decimal import Decimal

from app.models.receipt import Receipt, ReceiptItem


NUMBER_PATTERN = re.compile(r"^\d+(?:,\d{3})*(?:\.\d{1,4})?$")

UNIT_PATTERN = re.compile(
    r"^(UNIDAD|UNIDADES|UND|UNI|NIU|ZZ|KILOGRAMO|KILOGRAMOS|KG|KGM|SERVICIO|DOCENA|DOC|PAR|METRO|METROS|MTR|LITRO|LITROS|LTR)$",
    re.IGNORECASE
)

PAGE_MARKER_LINE_PATTERN = re.compile(r"^---\s*PÁGINA\s+\d+\s*---$")

TABLE_END_PATTERN = re.compile(
    r"^(Otros Cargos\s*:|Sub\s*Total\s+Ventas\s*:|Op\.\s*(?:Gravadas|Exoneradas|Inafectas)\s*:|Importe Total\s*:)",
    re.IGNORECASE
)

# Códigos conocidos de los servicios de la lavandería.
KNOWN_CODES = {
    "LAVESP",
    "LAVKG",
    "PLANCHADO",
    "BOL",
}


def parse_decimal(value: str) -> Decimal:
    """Convierte texto numérico con posibles comas de miles a Decimal."""
    return Decimal(str(value).replace(",", "").strip())


def clean_lines(text):
    """Elimina líneas vacías, marcadores de página y espacios innecesarios."""
    cleaned = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if PAGE_MARKER_LINE_PATTERN.fullmatch(stripped):
            continue
        cleaned.append(stripped)
    return cleaned


def is_quantity_start(lines, index):
    """
    Comprueba si una línea representa el inicio
    de un nuevo servicio.
    """

    line = lines[index]

    # Cantidad y unidad en una misma línea.
    parts = line.split()

    if (
        len(parts) == 2
        and NUMBER_PATTERN.fullmatch(parts[0])
        and UNIT_PATTERN.fullmatch(parts[1])
    ):
        return True

    # Cantidad en una línea y unidad en la siguiente.
    if (
        NUMBER_PATTERN.fullmatch(line)
        and index + 1 < len(lines)
        and UNIT_PATTERN.fullmatch(lines[index + 1])
    ):
        return True

    return False


def parse_item_chunk(chunk):
    """Interpreta un bloque correspondiente a un servicio."""

    if not chunk:
        return None

    # Cantidad y unidad
    first_parts = chunk[0].split()

    quantity = parse_decimal(first_parts[0])

    if len(first_parts) == 2:
        unit = first_parts[1].upper()
        body_start = 1
    else:
        unit = chunk[1].upper()
        body_start = 2

    # Los tres últimos importes son:
    # valor unitario, descuento e importe de venta.
    if len(chunk) < body_start + 4:
        raise ValueError(
            f"Bloque de servicio incompleto: {chunk}"
        )

    values = chunk[-3:]

    if not all(NUMBER_PATTERN.fullmatch(value) for value in values):
        raise ValueError(
            f"No se pudieron identificar los importes: {chunk}"
        )

    unit_price = parse_decimal(values[0])
    amount = parse_decimal(values[2])

    # El descuento se reconoce, pero no se muestra.
    description_lines = chunk[body_start:-3]

    code = ""
    description = ""

    if not description_lines:
        raise ValueError("Servicio sin descripción.")

    # Caso de códigos separados en varias líneas.
    if (
        len(description_lines) >= 3
        and description_lines[0].upper() == "PLANCH"
        and description_lines[1].upper() == "ADO"
    ):
        code = "PLANCHADO"
        description = " ".join(description_lines[2:])

    else:
        first_line = description_lines[0]
        first_parts = first_line.split(maxsplit=1)

        possible_code = first_parts[0].upper()

        if possible_code in KNOWN_CODES:
            code = possible_code

            remaining = []

            if len(first_parts) == 2:
                remaining.append(first_parts[1])

            remaining.extend(description_lines[1:])

            description = " ".join(remaining)

        else:
            description = " ".join(description_lines)

    description = re.sub(r"\s+", " ", description).strip()

    # Corregir paréntesis incompletos en descripciones.
    open_parentheses = description.count("(")
    close_parentheses = description.count(")")

    if open_parentheses > close_parentheses:
        description += ")" * (open_parentheses - close_parentheses)

    if not description:
        raise ValueError("No se pudo reconstruir la descripción.")

    return ReceiptItem(
        description=description,
        quantity=quantity,
        unit=unit,
        unit_price=unit_price,
        amount=amount,
        code=code
    )


def extract_items(text):
    """Extrae todos los servicios de la boleta."""

    lines = clean_lines(text)

    header_index = next(
        (
            index
            for index, line in enumerate(lines)
            if "Importe de Venta" in line
        ),
        None
    )

    if header_index is None:
        raise ValueError("No se encontró la tabla de servicios.")

    table_lines = []

    for line in lines[header_index + 1:]:

        if TABLE_END_PATTERN.match(line):
            break

        table_lines.append(line)

    starts = [
        index
        for index in range(len(table_lines))
        if is_quantity_start(table_lines, index)
    ]

    if not starts:
        raise ValueError("No se encontraron servicios en la boleta.")

    items = []

    for position, start in enumerate(starts):

        end = (
            starts[position + 1]
            if position + 1 < len(starts)
            else len(table_lines)
        )

        chunk = table_lines[start:end]

        item = parse_item_chunk(chunk)

        if item:
            items.append(item)

    return items


def extract_receipt_data(text: str, source_file: str = "") -> Receipt:
    """Extrae los datos generales y servicios de una boleta SUNAT."""

    def find_value(pattern, description):
        match = re.search(
            pattern,
            text,
            re.IGNORECASE | re.MULTILINE
        )

        if not match:
            raise ValueError(
                f"No se pudo identificar: {description}"
            )

        return match.group(1).strip()

    receipt_number = find_value(
        r"\b((?:EB\d{2}|B[A-Z0-9]\d{2})-\d+)\b",
        "Número de boleta"
    )

    issue_date = find_value(
        r"Fecha de Emisión\s*:?\s*(?:\n\s*:?\s*)?(\d{2}/\d{2}/\d{4})",
        "Fecha de emisión"
    )

    customer_name = find_value(
        r"Señor\(es\)\s*:?\s*\n?\s*:?\s*([^\n]+)",
        "Nombre del cliente"
    )

    total_text = find_value(
        r"Importe Total\s*:\s*\n?\s*S/\s*([\d,]+\.\d{2})",
        "Importe total"
    )

    rounding_match = re.search(
        r"Monto de Redondeo\s*:\s*\n?\s*S/\s*(-?[\d,]+\.\d{2})",
        text,
        re.IGNORECASE
    )

    rounding = (
        parse_decimal(rounding_match.group(1))
        if rounding_match
        else Decimal("0.00")
    )

    items = extract_items(text)

    return Receipt(
        receipt_number=receipt_number,
        issue_date=issue_date,
        customer_name=customer_name,
        total=parse_decimal(total_text),
        rounding=rounding,
        items=items,
        source_file=source_file
    )
