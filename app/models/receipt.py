
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class ReceiptItem:
    """Representa un servicio o artículo de una boleta."""

    description: str
    quantity: Decimal
    unit: str
    unit_price: Decimal
    amount: Decimal
    code: str = ""

    @property
    def is_by_weight(self) -> bool:
        """Identifica servicios de lavado al peso."""
        return (
            self.code.upper() == "LAVKG"
            or self.unit.upper() in {"KILOGRAMO", "KILOGRAMOS", "KG", "KGM"}
        )


@dataclass
class Receipt:
    """Representa los datos principales de una boleta SUNAT."""

    receipt_number: str
    issue_date: str
    customer_name: str
    total: Decimal

    rounding: Decimal = Decimal("0.00")
    items: list[ReceiptItem] = field(default_factory=list)
    source_file: str = ""

    @property
    def has_weight_service(self) -> bool:
        return any(item.is_by_weight for item in self.items)
