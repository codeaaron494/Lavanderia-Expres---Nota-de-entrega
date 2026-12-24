
from pathlib import Path

from app.services.pdf_reader import extract_pdf_text
from app.services.pdf_parser import extract_receipt_data
from app.services.pdf_generator import generate_delivery_note


# Rutas de prueba
pdf_path = Path(
    r"C:/Users/arons/Downloads/PDF-BOLETAEB01-24610610137691.pdf"
)

logo_path = Path(
    "app/resources/logo_lavanderia.webp"
)

output_path = Path(
    "notas_generadas/nota_prueba.pdf"
)


try:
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
        logo_path=logo_path,
        note_number="NE-000001"
    )

    print("NOTA GENERADA CORRECTAMENTE")
    print(f"Cliente: {receipt.customer_name}")
    print(f"Boleta asociada: {receipt.receipt_number}")
    print(f"Archivo: {result.resolve()}")

except Exception as error:
    print(f"ERROR AL GENERAR LA NOTA: {error}")
