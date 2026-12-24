
import argparse
from decimal import Decimal
from pathlib import Path

from app.services.pdf_reader import extract_pdf_text
from app.services.pdf_parser import extract_receipt_data


def main():
    parser = argparse.ArgumentParser(
        description="Prueba de lectura y extracción de datos de una boleta."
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

    text = extract_pdf_text(pdf_path)

    receipt = extract_receipt_data(
        text,
        source_file=str(pdf_path)
    )

    print("\n========== BOLETA ==========")
    print(f"Número: {receipt.receipt_number}")
    print(f"Cliente: {receipt.customer_name}")
    print(f"Fecha: {receipt.issue_date}")

    print("\n========== SERVICIOS ==========")

    for item in receipt.items:
        print(f"\nDescripción: {item.description}")
        print(f"Código: {item.code}")
        print(f"Cantidad: {item.quantity}")
        print(f"Unidad: {item.unit}")
        print(f"Precio unitario: S/ {item.unit_price}")
        print(f"Importe: S/ {item.amount}")
        print(f"¿Lavado al kilo?: {item.is_by_weight}")

    print("\n========== RESUMEN ==========")

    subtotal = sum(
        (item.amount for item in receipt.items),
        Decimal("0.00")
    )

    print(f"Subtotal de servicios: S/ {subtotal}")
    print(f"Redondeo: S/ {receipt.rounding}")
    print(f"Total SUNAT: S/ {receipt.total}")
    print(f"¿Contiene lavado al kilo?: {receipt.has_weight_service}")

    items_valid = all(
        item.quantity > 0
        and item.unit_price >= 0
        and item.amount >= 0
        for item in receipt.items
    )

    amounts_valid = (
        subtotal + receipt.rounding == receipt.total
    )

    if not receipt.items:
        print("VALIDACIÓN: SIN SERVICIOS")

    elif items_valid and amounts_valid:
        print("VALIDACIÓN: CORRECTA")

    else:
        print("VALIDACIÓN: REQUIERE REVISIÓN")

        if not items_valid:
            print("- Se encontraron importes o cantidades inválidas.")

        if not amounts_valid:
            print("- Los importes no coinciden con el total.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nERROR AL PROCESAR: {error}")
        raise SystemExit(1)
