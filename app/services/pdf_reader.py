
import pymupdf as fitz
from pathlib import Path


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
    Comprueba si el PDF contiene texto seleccionable.
    """

    text = extract_pdf_text(pdf_path)

    return bool(text.strip())
