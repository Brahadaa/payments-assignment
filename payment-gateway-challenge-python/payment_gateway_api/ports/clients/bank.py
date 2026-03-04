"""Port: BankClient protocol — how the gateway talks to an acquiring bank."""
from typing import Protocol

from payment_gateway_api.dtos.bank import BankPaymentRequest, BankPaymentResponse


class BankClient(Protocol):
    """Port: How the gateway talks to an acquiring bank."""

    async def process_payment(
        self, request: BankPaymentRequest
    ) -> BankPaymentResponse: ...
