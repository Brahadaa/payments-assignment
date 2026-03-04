from dataclasses import dataclass
from uuid import UUID

from payment_gateway_api.domain.enums import PaymentStatus


@dataclass
class Payment:
    """Domain entity representing a processed payment.

    Note: This model intentionally does NOT store CVV or full card number.
    CVV is discarded after the bank call. Only last 4 card digits are kept.
    """
    id: UUID
    status: PaymentStatus
    last_four_card_digits: str
    expiry_month: int
    expiry_year: int
    currency: str
    amount: int
    authorization_code: str = ""

    def __repr__(self) -> str:
        """Safe repr that never exposes sensitive data."""
        return (
            f"Payment(id={self.id}, status={self.status.value}, "
            f"last_four=****{self.last_four_card_digits})"
        )
