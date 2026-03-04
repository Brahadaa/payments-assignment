"""Data transfer objects for bank communication."""
from dataclasses import dataclass


@dataclass
class BankPaymentRequest:
    """Data sent to the acquiring bank."""
    card_number: str
    expiry_month: int
    expiry_year: int
    currency: str
    amount: int
    cvv: str


@dataclass
class BankPaymentResponse:
    """Response received from the acquiring bank."""
    authorized: bool
    authorization_code: str
