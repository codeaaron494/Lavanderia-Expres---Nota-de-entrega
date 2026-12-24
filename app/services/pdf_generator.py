
from pathlib import Path
from html import escape
import sys
from tempfile import TemporaryDirectory
from decimal import Decimal

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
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
# COLORES Y CONSTANTES DE LA PLANTILLA
# =========================================================

BLUE = colors.HexColor("#246BA5")
DARK = colors.HexColor("#263445")
GRAY = colors.HexColor("#475569")
LIGHT_BLUE = colors.HexColor("#EAF1F7")
SOFT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#DCE5ED")

BUSINESS_NAME = "LAVANDERÍA EXPRÉS"
BUSINESS_SLOGAN = "Cuidamos tus prendas"
BUSINESS_ADDRESS = "Cal. Corot 177, San Borja"
BUSINESS_HOURS = "Lun–Dom: 8am – 8pm"
BUSINESS_PHONE = "904 595 675"
WHATSAPP_LABEL = "Pedidos y delivery"
PAYMENT_LABEL = f"Yape / Plin · {BUSINESS_PHONE}"
PAYMENT_HOLDER = "Titular: Aaron Sal y Rosas"
CONTACTLESS_LABEL = "Tarjeta Sin Contacto - izipay"

RESOURCE_EXTENSIONS = (".png", ".jpg", ".webp")


# =========================================================
# RESOLUCIÓN Y CONVERSIÓN DE RECURSOS GRÁFICOS
# =========================================================

def _resource_search_dirs() -> list[Path]:
    """Directorios donde buscar recursos (prioriza PyInstaller sys._MEIPASS)."""
    dirs = []
    meipass_dir = getattr(sys, "_MEIPASS", None)
    if meipass_dir:
        dirs.append(Path(meipass_dir) / "app" / "resources")
    dirs.append(Path(__file__).resolve().parents[2] / "app" / "resources")
    return dirs


def resolve_resource_path(
    stem: str,
    extensions: tuple[str, ...] = RESOURCE_EXTENSIONS,
) -> Path | None:
    """
    Busca un recurso en app/resources/ (compatible con PyInstaller sys._MEIPASS)
    probando las extensiones indicadas en orden.
    """
    for base_dir in _resource_search_dirs():
        if not base_dir.is_dir():
            continue
        for ext in extensions:
            candidate = base_dir / f"{stem}{ext}"
            if candidate.is_file():
                return candidate
    return None


def resolve_logo_path(logo_path=None) -> Path:
    """
    Resuelve la ruta de logo_lavanderia.webp con compatibilidad PyInstaller
    (sys._MEIPASS) y fallback a la ruta del proyecto.
    """
    if logo_path is not None:
        candidate = Path(logo_path)
        if candidate.is_file():
            return candidate

    found = resolve_resource_path("logo_lavanderia", (".webp", ".png", ".jpg"))
    if found is not None:
        return found

    if logo_path is not None:
        return Path(logo_path)

    return Path(__file__).resolve().parents[2] / "app" / "resources" / "logo_lavanderia.webp"


def _convert_image_to_png(
    source_path: Path,
    target_png: Path,
    max_px: int = 600,
) -> tuple[int, int]:
    """
    Convierte una imagen (WebP/PNG/JPG) a un PNG temporal optimizado usando Qt,
    con fallback a Pillow. Devuelve las dimensiones (ancho, alto) en píxeles.
    """
    image = QImage(str(source_path))

    if not image.isNull():
        if max(image.width(), image.height()) > max_px:
            image = image.scaled(
                max_px,
                max_px,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        if image.save(str(target_png), "PNG"):
            return image.width(), image.height()

    try:
        from PIL import Image as PILImage
    except ImportError as error:
        raise ValueError(
            f"No se pudo convertir {source_path.name} con Qt y Pillow no está disponible."
        ) from error

    try:
        with PILImage.open(source_path) as pil_image:
            rgba = pil_image.convert("RGBA")
            if max(rgba.width, rgba.height) > max_px:
                rgba.thumbnail((max_px, max_px), PILImage.Resampling.LANCZOS)
            rgba.save(target_png, format="PNG")
            return rgba.width, rgba.height
    except Exception as error:
        raise ValueError(
            f"No se pudo cargar ni convertir la imagen {source_path.name}: {error}"
        ) from error


def _convert_logo_to_png(logo_path: Path, target_png: Path) -> None:
    """Compatibilidad con llamadas existentes: convierte el isotipo a PNG."""
    _convert_image_to_png(logo_path, target_png, max_px=600)


def _fit_image(
    png_path: Path,
    px_width: int,
    px_height: int,
    max_width: float,
    max_height: float,
) -> Image:
    """Crea un Image de ReportLab manteniendo la proporción original."""
    if px_width <= 0 or px_height <= 0:
        return Image(str(png_path), width=max_width, height=max_height, mask="auto")

    scale = min(max_width / px_width, max_height / px_height)
    return Image(
        str(png_path),
        width=px_width * scale,
        height=px_height * scale,
        mask="auto",
    )


def _format_currency(value: Decimal) -> str:
    """Formatea un importe Decimal como moneda peruana con comas de miles."""
    return f"S/ {Decimal(value):,.2f}"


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
    logo_path = resolve_logo_path(logo_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not logo_path.exists():
        raise FileNotFoundError(
            f"No se encontró el logo: {logo_path}"
        )

    has_weight = bool(
        getattr(receipt, "has_weight_service", False)
        or any(getattr(item, "is_by_weight", False) for item in receipt.items)
    )

    # =====================================================
    # ESTILOS DEL DOCUMENTO
    # =====================================================

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="BusinessName",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=16.5,
        textColor=BLUE,
        leading=18,
        spaceAfter=1
    ))

    styles.add(ParagraphStyle(
        name="BusinessMeta",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=GRAY,
        leading=11.5
    ))

    styles.add(ParagraphStyle(
        name="DocumentTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        alignment=TA_RIGHT,
        textColor=DARK,
        leading=15
    ))

    styles.add(ParagraphStyle(
        name="SectionTitle",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=8.8,
        textColor=BLUE,
        leading=11,
        spaceBefore=0,
        spaceAfter=4
    ))

    styles.add(ParagraphStyle(
        name="InfoLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=DARK
    ))

    styles.add(ParagraphStyle(
        name="InfoValue",
        parent=styles["Normal"],
        fontSize=8.2,
        leading=11,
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
        name="TableTextCenter",
        parent=styles["TableText"],
        alignment=TA_CENTER
    ))

    styles.add(ParagraphStyle(
        name="Notice",
        parent=styles["Normal"],
        fontSize=7.8,
        leading=11,
        textColor=DARK
    ))

    styles.add(ParagraphStyle(
        name="ContactText",
        parent=styles["Normal"],
        fontSize=8,
        leading=11.5,
        textColor=DARK
    ))

    styles.add(ParagraphStyle(
        name="ContactRight",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.8,
        leading=13,
        alignment=TA_CENTER,
        textColor=BLUE
    ))

    styles.add(ParagraphStyle(
        name="IconFallback",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=6.8,
        leading=8,
        alignment=TA_CENTER,
        textColor=BLUE
    ))

    styles.add(ParagraphStyle(
        name="Footer",
        parent=styles["Normal"],
        fontSize=8,
        alignment=TA_CENTER,
        textColor=GRAY,
        leading=12
    ))

    # =====================================================
    # CONFIGURACIÓN DEL PDF A4 (ancho útil: 174 mm)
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

    with TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        # =================================================
        # 1. ENCABEZADO FIJO
        # =================================================

        converted_logo = temp_path / "logo.png"
        logo_w, logo_h = _convert_image_to_png(
            logo_path, converted_logo, max_px=600
        )
        logo = _fit_image(
            converted_logo, logo_w, logo_h, 22 * mm, 22 * mm
        )
        logo.hAlign = "LEFT"

        business_block = Paragraph(
            f"<font name='Helvetica-Bold' size='16' color='#246BA5'>"
            f"{escape(BUSINESS_NAME)}</font><br/>"
            f"<font size='8.5' color='#475569'>{escape(BUSINESS_SLOGAN)}</font><br/>"
            f"<font size='8' color='#475569'>{escape(BUSINESS_ADDRESS)}</font>",
            styles["BusinessMeta"],
        )

        title_block = Paragraph(
            "<b>NOTA DE ENTREGA</b><br/>"
            f"<font name='Helvetica-Bold' size='9' color='#246BA5'>"
            f"N.° {escape(str(note_number))}</font>",
            styles["DocumentTitle"],
        )

        header = Table(
            [[logo, business_block, title_block]],
            colWidths=[26 * mm, 92 * mm, 56 * mm]
        )
        header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (2, 0), (2, 0), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LINEBELOW", (0, 0), (-1, -1), 1.2, BLUE),
        ]))

        elements.append(header)
        elements.append(Spacer(1, 6 * mm))

        # =================================================
        # 2. BLOQUE UNIFICADO: INFORMACIÓN DEL CLIENTE
        # =================================================

        elements.append(Paragraph(
            "INFORMACIÓN DEL CLIENTE",
            styles["SectionTitle"]
        ))

        service_type_text = "Lavado al kilo" if has_weight else "Por unidad"

        customer_data = [
            [
                Paragraph("CLIENTE:", styles["InfoLabel"]),
                Paragraph(escape(receipt.customer_name), styles["InfoValue"]),
                Paragraph("FECHA:", styles["InfoLabel"]),
                Paragraph(escape(receipt.issue_date), styles["InfoValue"]),
            ],
            [
                Paragraph("COMPROBANTE:", styles["InfoLabel"]),
                Paragraph(escape(receipt.receipt_number), styles["InfoValue"]),
                Paragraph("TIPO DE SERVICIO:", styles["InfoLabel"]),
                Paragraph(escape(service_type_text), styles["InfoValue"]),
            ],
        ]

        customer_table = Table(
            customer_data,
            colWidths=[31 * mm, 56 * mm, 34 * mm, 53 * mm]
        )
        customer_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("LINEBEFORE", (2, 0), (2, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("LEFTPADDING", (1, 0), (1, -1), 2),
            ("LEFTPADDING", (3, 0), (3, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 5.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
        ]))

        elements.append(customer_table)
        elements.append(Spacer(1, 6 * mm))

        # =================================================
        # 3. TABLA: DETALLE DE PRENDAS Y SERVICIOS
        # =================================================

        elements.append(Paragraph(
            "DETALLE DE PRENDAS Y SERVICIOS",
            styles["SectionTitle"]
        ))

        service_data = [[
            "Cant.",
            "Unidad",
            "Descripción",
            "P. unit.",
            "Importe"
        ]]

        for item in receipt.items:
            quantity_text = format(item.quantity.normalize(), "f")

            service_data.append([
                quantity_text,
                Paragraph(escape(item.unit), styles["TableTextCenter"]),
                Paragraph(escape(item.description), styles["TableText"]),
                _format_currency(item.unit_price),
                _format_currency(item.amount),
            ])

        service_table = Table(
            service_data,
            colWidths=[14 * mm, 25 * mm, 79 * mm, 28 * mm, 28 * mm],
            repeatRows=1
        )
        service_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BLUE),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 8),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 1), (-1, -1), 8),
            ("TEXTCOLOR", (0, 1), (-1, -1), DARK),
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT_BG]),
            ("ALIGN", (0, 0), (1, -1), "CENTER"),
            ("ALIGN", (2, 0), (2, -1), "LEFT"),
            ("ALIGN", (3, 0), (4, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5.5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5.5),
            ("TOPPADDING", (0, 0), (-1, -1), 6.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6.5),
        ]))

        elements.append(service_table)
        elements.append(Spacer(1, 5 * mm))

        # =================================================
        # 4. OBSERVACIONES (IZQ) Y TOTALES (DER)
        # =================================================

        subtotal = sum(
            (item.amount for item in receipt.items),
            Decimal("0.00")
        )

        obs_elements = [
            Paragraph("OBSERVACIONES", styles["SectionTitle"]),
            Paragraph(
                "Conserve esta nota para facilitar la identificación "
                "de sus prendas.",
                styles["Notice"],
            ),
        ]

        if has_weight:
            obs_elements.append(Spacer(1, 2 * mm))
            obs_elements.append(Paragraph(
                "Las prendas recibidas bajo la modalidad de lavado "
                "al kilo no cuentan con garantía por daños o "
                "alteraciones derivados de sus condiciones, composición "
                "o estado previo. Esto no limita la responsabilidad "
                "que corresponda a la lavandería por daños atribuibles "
                "a su servicio.",
                styles["Notice"],
            ))

        summary_data = [
            ["Subtotal:", _format_currency(subtotal)],
            ["Redondeo:", _format_currency(receipt.rounding)],
            ["TOTAL:", _format_currency(receipt.total)],
        ]

        summary_table = Table(
            summary_data,
            colWidths=[28 * mm, 38 * mm],
            hAlign="RIGHT"
        )
        summary_table.setStyle(TableStyle([
            ("ALIGN", (0, 0), (0, -1), "LEFT"),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, 1), "Helvetica"),
            ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 1), 8.2),
            ("FONTSIZE", (0, 2), (-1, 2), 10.5),
            ("TEXTCOLOR", (0, 0), (-1, 1), GRAY),
            ("TEXTCOLOR", (0, 2), (-1, 2), BLUE),
            ("LINEABOVE", (0, 2), (-1, 2), 1, BLUE),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))

        obs_totals_table = Table(
            [[obs_elements, "", summary_table]],
            colWidths=[98 * mm, 10 * mm, 66 * mm]
        )
        obs_totals_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))

        elements.append(obs_totals_table)
        elements.append(Spacer(1, 8 * mm))

        # =================================================
        # 5. PIE DE CONTACTO, PAGOS E ÍCONOS
        # =================================================

        def _load_icon_flowable(stem, max_w, max_h, fallback_label, png_name):
            icon_path = resolve_resource_path(stem)
            if icon_path is not None:
                try:
                    target = temp_path / png_name
                    w, h = _convert_image_to_png(icon_path, target, max_px=320)
                    img = _fit_image(target, w, h, max_w, max_h)
                    img.hAlign = "CENTER"
                    return img
                except ValueError:
                    pass
            return Paragraph(fallback_label, styles["IconFallback"])

        wsp_flowable = _load_icon_flowable(
            "wsp_logo", 6.2 * mm, 5.5 * mm, "[WA]", "wsp_logo.png"
        )
        pay_flowable = _load_icon_flowable(
            "Plin_yape_logo", 12 * mm, 6.8 * mm, "[YAPE/PLIN]", "plin_yape_logo.png"
        )
        contactless_flowable = _load_icon_flowable(
            "pago_sin_contacto_logo",
            10 * mm,
            6.5 * mm,
            "[TARJETA]",
            "pago_sin_contacto_logo.png",
        )

        contact_left = Table(
            [
                [
                    wsp_flowable,
                    Paragraph(
                        f"<b>{escape(WHATSAPP_LABEL)}</b>",
                        styles["ContactText"],
                    ),
                ],
                [
                    pay_flowable,
                    Paragraph(
                        f"<b>{escape(PAYMENT_LABEL)}</b><br/>"
                        f"<font size='7.6' color='#475569'>"
                        f"{escape(PAYMENT_HOLDER)}</font>",
                        styles["ContactText"],
                    ),
                ],
                [
                    contactless_flowable,
                    Paragraph(
                        f"<b>{escape(CONTACTLESS_LABEL)}</b>",
                        styles["ContactText"],
                    ),
                ],
            ],
            colWidths=[16 * mm, 92 * mm]
        )
        contact_left.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 1.8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.8),
        ]))

        contact_right = Paragraph(
            "<font name='Helvetica-Bold' size='6.8' color='#64748B'>"
            "HORARIO DE ATENCIÓN</font><br/>"
            f"<b>{escape(BUSINESS_HOURS)}</b>",
            styles["ContactRight"],
        )

        contact_box = Table(
            [[contact_left, contact_right]],
            colWidths=[108 * mm, 66 * mm]
        )
        contact_box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), SOFT_BG),
            ("BACKGROUND", (1, 0), (1, 0), LIGHT_BLUE),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("LINEBEFORE", (1, 0), (1, 0), 0.6, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (1, 0), "CENTER"),
            ("LEFTPADDING", (0, 0), (0, 0), 10),
            ("RIGHTPADDING", (0, 0), (0, 0), 8),
            ("LEFTPADDING", (1, 0), (1, 0), 10),
            ("RIGHTPADDING", (1, 0), (1, 0), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))

        elements.append(contact_box)
        elements.append(Spacer(1, 6 * mm))

        # =================================================
        # 6. CIERRE CENTRADO
        # =================================================

        elements.append(Paragraph(
            "<b>¡Gracias por confiar en nosotros!</b><br/>"
            "Su Boleta de Venta Electrónica ha sido enviada por WhatsApp.<br/>"
            "<font size='7.4' color='#64748B'>"
            "Documento complementario de entrega. No sustituye al comprobante."
            "</font>",
            styles["Footer"]
        ))

        # =================================================
        # GENERAR PDF
        # =================================================

        document.build(elements)

    return output_path
