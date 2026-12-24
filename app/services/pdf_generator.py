
from pathlib import Path
from html import escape
from tempfile import TemporaryDirectory
from decimal import Decimal

from PySide6.QtGui import QImage

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
)


# =========================================================
# COLORES DE LA PLANTILLA
# =========================================================

BLUE = colors.HexColor("#246BA5")
DARK = colors.HexColor("#263445")
GRAY = colors.HexColor("#475569")
LIGHT_BLUE = colors.HexColor("#EAF1F7")


# =========================================================
# GENERADOR DE NOTAS DE ENTREGA
# =========================================================

def generate_delivery_note(
    receipt,
    output_path,
    logo_path,
    note_number
):
    """
    Genera una nota de entrega A4 a partir de una boleta procesada.

    Args:
        receipt: Objeto Receipt.
        output_path: Ruta donde se guardará el PDF.
        logo_path: Ruta del isotipo original.
        note_number: Número identificador de la nota.
    """

    output_path = Path(output_path)
    logo_path = Path(logo_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not logo_path.exists():
        raise FileNotFoundError(
            f"No se encontró el logo: {logo_path}"
        )

    # =====================================================
    # ESTILOS DEL DOCUMENTO
    # =====================================================

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="BusinessName",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=17,
        textColor=BLUE,
        leading=20,
        spaceAfter=2
    ))

    styles.add(ParagraphStyle(
        name="Subtitle",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=GRAY
    ))

    styles.add(ParagraphStyle(
        name="DocumentTitle",
        parent=styles["Heading2"],
        fontSize=12,
        alignment=TA_RIGHT,
        textColor=DARK,
        leading=16
    ))

    styles.add(ParagraphStyle(
        name="SectionTitle",
        parent=styles["Heading3"],
        fontSize=9,
        textColor=BLUE,
        leading=12,
        spaceBefore=5,
        spaceAfter=6
    ))

    styles.add(ParagraphStyle(
        name="NormalSmall",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=DARK
    ))

    styles.add(ParagraphStyle(
        name="TableText",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        textColor=DARK
    ))

    styles.add(ParagraphStyle(
        name="Total",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=16,
        alignment=TA_RIGHT,
        textColor=BLUE
    ))

    styles.add(ParagraphStyle(
        name="Footer",
        parent=styles["Normal"],
        fontSize=8,
        alignment=TA_CENTER,
        textColor=GRAY,
        leading=11
    ))

    styles.add(ParagraphStyle(
        name="Notice",
        parent=styles["Normal"],
        fontSize=8,
        leading=12,
        textColor=DARK
    ))

    # =====================================================
    # CONFIGURACIÓN DEL PDF A4
    # =====================================================

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm
    )

    elements = []

    # =====================================================
    # CONVERSIÓN DEL LOGO WEBP A PNG
    # =====================================================

    with TemporaryDirectory() as temp_dir:

        converted_logo = Path(temp_dir) / "logo.png"

        image = QImage(str(logo_path))

        if image.isNull():
            raise ValueError(
                "No se pudo cargar la imagen del logo."
            )

        if not image.save(str(converted_logo), "PNG"):
            raise ValueError(
                "No se pudo convertir el logo a PNG."
            )

        logo = Image(
            str(converted_logo),
            width=22 * mm,
            height=22 * mm
        )

        logo.hAlign = "LEFT"

        # =================================================
        # ENCABEZADO
        # =================================================

        header_data = [[
            logo,

            Paragraph(
                "<b>LAVANDERÍA EXPRÉS</b><br/>"
                "<font size='8' color='#475569'>"
                "CUIDAMOS TUS PRENDAS"
                "</font>",
                styles["BusinessName"]
            ),

            Paragraph(
                "<b>NOTA DE ENTREGA</b><br/>"
                f"<font size='8'>N.º {escape(str(note_number))}</font>",
                styles["DocumentTitle"]
            )
        ]]

        header = Table(
            header_data,
            colWidths=[27 * mm, 88 * mm, 59 * mm]
        )

        header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (2, 0), (2, 0), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LINEBELOW", (0, 0), (-1, -1), 1, BLUE),
        ]))

        elements.append(header)
        elements.append(Spacer(1, 7 * mm))

        # =================================================
        # INFORMACIÓN DEL CLIENTE
        # =================================================

        elements.append(Paragraph(
            "INFORMACIÓN DEL CLIENTE",
            styles["SectionTitle"]
        ))

        customer_data = [
            [
                Paragraph(
                    "<b>CLIENTE</b><br/>"
                    f"{escape(receipt.customer_name)}",
                    styles["NormalSmall"]
                ),

                Paragraph(
                    "<b>FECHA</b><br/>"
                    f"{escape(receipt.issue_date)}",
                    styles["NormalSmall"]
                )
            ],

            [
                Paragraph(
                    "<b>COMPROBANTE ASOCIADO</b><br/>"
                    f"{escape(receipt.receipt_number)}",
                    styles["NormalSmall"]
                ),

                Paragraph(
                    "<b>TIPO DE SERVICIO</b><br/>"
                    + (
                        "Incluye lavado al kilo"
                        if receipt.has_weight_service
                        else "Servicios por unidad"
                    ),
                    styles["NormalSmall"]
                )
            ]
        ]

        customer_table = Table(
            customer_data,
            colWidths=[87 * mm, 87 * mm]
        )

        customer_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCE5ED")),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DCE5ED")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))

        elements.append(customer_table)
        elements.append(Spacer(1, 6 * mm))

        # =================================================
        # DETALLE DE PRENDAS Y SERVICIOS
        # =================================================

        elements.append(Paragraph(
            "DETALLE DE PRENDAS Y SERVICIOS",
            styles["SectionTitle"]
        ))

        service_data = [[
            "Cant.",
            "Unidad",
            "Descripción",
            "P. unitario",
            "Importe"
        ]]

        for item in receipt.items:

            # Evitar decimales innecesarios en cantidades enteras.
            quantity_text = format(
                item.quantity.normalize(),
                "f"
            )

            service_data.append([
                quantity_text,

                escape(item.unit),

                Paragraph(
                    escape(item.description),
                    styles["TableText"]
                ),

                f"S/ {item.unit_price:.2f}",

                f"S/ {item.amount:.2f}"
            ])

        service_table = Table(
            service_data,
            colWidths=[
                17 * mm,
                23 * mm,
                77 * mm,
                29 * mm,
                28 * mm
            ],
            repeatRows=1
        )

        service_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BLUE),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 8),
            ("FONTSIZE", (0, 1), (-1, -1), 8),
            ("TEXTCOLOR", (0, 1), (-1, -1), DARK),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DCE5ED")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                colors.HexColor("#F8FAFC")
            ]),
            ("ALIGN", (0, 0), (1, -1), "CENTER"),
            ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))

        elements.append(service_table)
        elements.append(Spacer(1, 5 * mm))

        # =================================================
        # RESUMEN DE IMPORTES
        # =================================================

        subtotal = sum(
            (item.amount for item in receipt.items),
            Decimal("0.00")
        )

        summary_data = [
            ["Subtotal de servicios", f"S/ {subtotal:.2f}"],
            ["Redondeo", f"S/ {receipt.rounding:.2f}"],
            ["TOTAL", f"S/ {receipt.total:.2f}"]
        ]

        summary_table = Table(
            summary_data,
            colWidths=[50 * mm, 35 * mm],
            hAlign="RIGHT"
        )

        summary_table.setStyle(TableStyle([
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, 1), "Helvetica"),
            ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 1), 8),
            ("FONTSIZE", (0, 2), (-1, 2), 10),
            ("TEXTCOLOR", (0, 0), (-1, 1), GRAY),
            ("TEXTCOLOR", (0, 2), (-1, 2), BLUE),
            ("LINEABOVE", (0, 2), (-1, 2), 1, BLUE),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))

        elements.append(summary_table)
        elements.append(Spacer(1, 8 * mm))

        # =================================================
        # OBSERVACIONES
        # =================================================

        elements.append(Paragraph(
            "OBSERVACIONES",
            styles["SectionTitle"]
        ))

        elements.append(Paragraph(
            "Conserve esta nota para facilitar la identificación "
            "de sus prendas.",
            styles["Notice"]
        ))

        # El aviso aparece si existe al menos un servicio
        # de lavado al kilo, aunque haya otros servicios.

        if receipt.has_weight_service:

            elements.append(Spacer(1, 2 * mm))

            elements.append(Paragraph(
                "Las prendas recibidas bajo la modalidad de lavado "
                "al kilo no cuentan con garantía por daños o "
                "alteraciones derivados de sus condiciones, composición "
                "o estado previo. Esto no limita la responsabilidad "
                "que corresponda a la lavandería por daños atribuibles "
                "a su servicio.",
                styles["Notice"]
            ))

        elements.append(Spacer(1, 9 * mm))

        # =================================================
        # PIE DE PÁGINA
        # =================================================

        elements.append(Paragraph(
            "<b>¡Gracias por confiar en nosotros!</b><br/>"
            "Documento complementario de entrega. "
            "No sustituye el comprobante electrónico.",
            styles["Footer"]
        ))

        # =================================================
        # GENERAR PDF
        # =================================================

        document.build(elements)

    return output_path
