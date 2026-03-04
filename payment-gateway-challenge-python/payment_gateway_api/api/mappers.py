"""Mappers: Domain → API response conversions.

Kept separate from routes so mapping logic is reusable
across API versions or different response formats.
"""
from payment_gateway_api.api.schemas import PaymentResponse
from payment_gateway_api.domain.models import Payment


def to_payment_response(payment: Payment) -> PaymentResponse:
    """Convert a domain Payment to an API response."""
    return PaymentResponse(
        id=str(payment.id),
        status=payment.status.value,
        last_four_card_digits=payment.last_four_card_digits,
        expiry_month=payment.expiry_month,
        expiry_year=payment.expiry_year,
        currency=payment.currency,
        amount=payment.amount,
    )
