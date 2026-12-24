
import re

import pymupdf as fitz
from pathlib import Path


PAGE_MARKER_PATTERN = re.compile(
    r"^---\s*PÁGINA\s+\d+\s*---\s*$",
    re.MULTILINE
)


def strip_page_markers(text: str) -> str:
    """Elimina los marcadores de página añadidos por extract_pdf_text."""
    return PAGE_MARKER_PATTERN.sub("", text)


def extract_pdf_text(pdf_path):
    """
    Extrae el texto de todas las páginas de un PDF.
    """

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {pdf_path}"
        )

    text_content = []

    with fitz.open(pdf_path) as document:

        for page_number, page in enumerate(document, start=1):

            page_text = page.get_text("text")

            text_content.append(
                f"--- PÁGINA {page_number} ---\n{page_text}"
            )

    return "\n".join(text_content)


def has_extractable_text(pdf_path):
    """
    Comprueba si el PDF contiene texto seleccionable real,
    ignorando los encabezados de página generados por el lector.
    """

    text = extract_pdf_text(pdf_path)

    return bool(strip_page_markers(text).strip())
