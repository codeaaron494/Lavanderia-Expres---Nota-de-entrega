
import argparse
from pathlib import Path

from app.services.pdf_reader import extract_pdf_text
from app.services.pdf_parser import extract_receipt_data
from app.services.pdf_generator import generate_delivery_note


PROJECT_ROOT = Path(__file__).resolve().parent

LOGO_PATH = (
    PROJECT_ROOT / "app" / "resources" / "logo_lavanderia.webp"
)

OUTPUT_DIR = PROJECT_ROOT / "tests" / "resultados"


def main():
    parser = argparse.ArgumentParser(
        description="Prueba de generación de una nota de entrega."
    )

    parser.add_argument(
        "pdf",
        type=Path,
        help="Ruta del archivo PDF que se desea procesar."
    )

    args = parser.parse_args()
    pdf_path = args.pdf.resolve()

    if not pdf_path.is_file():
        raise FileNotFoundError(
            f"No se encontró el archivo PDF: {pdf_path}"
        )

    if not LOGO_PATH.is_file():
        raise FileNotFoundError(
            f"No se encontró el logo: {LOGO_PATH}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / "nota_prueba.pdf"

    # Leer comprobante
    text = extract_pdf_text(pdf_path)

    # Interpretar datos
    receipt = extract_receipt_data(
        text,
        source_file=str(pdf_path)
    )

    # Generar nota
    result = generate_delivery_note(
        receipt=receipt,
        output_path=output_path,
        logo_path=LOGO_PATH,
        note_number="NE-PRUEBA-000001"
    )

    print("\nNOTA GENERADA CORRECTAMENTE")
    print(f"Cliente: {receipt.customer_name}")
    print(f"Boleta asociada: {receipt.receipt_number}")
    print(f"Archivo: {result.resolve()}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nERROR AL GENERAR LA NOTA: {error}")
        raise SystemExit(1)
